FROM node:22-slim

RUN corepack enable
WORKDIR /app

# Build context: the repository root (one pnpm workspace, one lockfile).
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/api-client/package.json packages/api-client/
RUN pnpm install --frozen-lockfile --filter @blossom/web...

COPY packages/api-client packages/api-client
COPY apps/web apps/web

WORKDIR /app/apps/web
EXPOSE 5173
CMD ["pnpm", "dev"]
