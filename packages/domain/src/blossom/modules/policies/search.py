from sqlalchemy import TextClause, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from blossom.modules.policies.contract import PolicyChunkView, PolicyHit
from blossom.modules.policies.documents import TS_CONFIG_BY_LANGUAGE
from blossom.modules.policies.models import PolicyChunk, PolicyDocument

RECIPROCAL_RANK_SMOOTHING = 60
CANDIDATES_PER_RANKING = 20

KEYWORD_RANKING = """
kw_matches AS (
  SELECT c.id, ts_rank_cd(c.tsv, any_word.query) AS rank
  FROM unnest(CAST(:ts_configs AS regconfig[])) AS config(name)
  CROSS JOIN LATERAL (
    SELECT to_tsquery(
      config.name, replace(plainto_tsquery(config.name, :query)::text, ' & ', ' | ')
    ) AS query
  ) any_word
  JOIN policy_chunks c ON c.ts_config = config.name AND c.tsv @@ any_word.query
),
kw AS (
  SELECT id, RANK() OVER (ORDER BY rank DESC) AS r
  FROM kw_matches ORDER BY rank DESC LIMIT :candidates
)"""

READY_HITS = """
SELECT f.id, f.score, c.heading, c.content, d.title, d.id AS document_id
FROM fused f
JOIN policy_chunks c ON c.id = f.id
JOIN policy_documents d ON d.id = c.document_id
WHERE d.status IN ('ready', 'ready_partial')
ORDER BY f.score DESC LIMIT :top
"""

HYBRID_SQL = text(
    f"""
WITH sem AS (
  SELECT id, RANK() OVER (ORDER BY embedding <=> CAST(:query_vector AS vector)) AS r
  FROM policy_chunks WHERE embedding IS NOT NULL
  ORDER BY embedding <=> CAST(:query_vector AS vector) LIMIT :candidates
),
{KEYWORD_RANKING},
fused AS (
  SELECT COALESCE(sem.id, kw.id) AS id,
         COALESCE(1.0 / (:smoothing + sem.r), 0) + COALESCE(1.0 / (:smoothing + kw.r), 0) AS score
  FROM sem FULL OUTER JOIN kw ON sem.id = kw.id
)
{READY_HITS}"""
)

KEYWORD_SQL = text(
    f"""
WITH {KEYWORD_RANKING.strip()},
fused AS (SELECT kw.id, 1.0 / (:smoothing + kw.r) AS score FROM kw)
{READY_HITS}"""
)


async def search_chunks(
    session: AsyncSession, query: str, query_vector: list[float] | None, top: int
) -> list[PolicyHit]:
    statement: TextClause = KEYWORD_SQL if query_vector is None else HYBRID_SQL
    parameters: dict[str, object] = {
        "query": query,
        "ts_configs": sorted(set(TS_CONFIG_BY_LANGUAGE.values())),
        "candidates": CANDIDATES_PER_RANKING,
        "smoothing": RECIPROCAL_RANK_SMOOTHING,
        "top": top,
    }
    if query_vector is not None:
        parameters["query_vector"] = str(query_vector)
    rows = await session.execute(statement, parameters)
    return [
        PolicyHit(
            chunk_id=row.id,
            document_id=row.document_id,
            document_title=row.title,
            heading=row.heading,
            content=row.content,
            score=float(row.score),
        )
        for row in rows
    ]


async def chunks_by_id(session: AsyncSession, chunk_ids: list[int]) -> dict[int, PolicyChunkView]:
    rows = await session.execute(
        select(PolicyChunk.id, PolicyDocument.title, PolicyChunk.heading, PolicyChunk.content)
        .join(PolicyDocument, PolicyDocument.id == PolicyChunk.document_id)
        .where(PolicyChunk.id.in_(chunk_ids))
    )
    return {
        row.id: PolicyChunkView(
            chunk_id=row.id, document_title=row.title, heading=row.heading, content=row.content
        )
        for row in rows
    }
