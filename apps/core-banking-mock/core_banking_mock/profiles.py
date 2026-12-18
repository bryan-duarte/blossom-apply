from datetime import date
from decimal import Decimal

from core_banking_mock.errors import MemberNotFound
from core_banking_mock.schemas import MemberProfile, MemberRecord

VISIBLE_PHONE_DIGITS = 2

MEMBERS = {
    record.member_id: record
    for record in (
        MemberRecord(
            member_id=301,
            name="Ana Torres",
            email="ana.torres@example.com",
            phone="555-201-3142",
            member_since=date(2019, 4, 2),
        ),
        MemberRecord(
            member_id=288,
            name="Ben Carter",
            email="ben.carter@example.com",
            phone="555-201-2288",
            member_since=date(2017, 1, 15),
        ),
        MemberRecord(
            member_id=276,
            name="Chloe Diaz",
            email="chloe.diaz@example.com",
            phone="555-201-2276",
            member_since=date(2021, 6, 9),
        ),
        MemberRecord(
            member_id=254,
            name="David Evans",
            email="david.evans@example.com",
            phone="555-201-2254",
            member_since=date(2015, 11, 30),
        ),
        MemberRecord(
            member_id=312,
            name="Elena Ford",
            email="elena.ford@example.com",
            phone="555-201-2312",
            member_since=date(2020, 3, 18),
        ),
        MemberRecord(
            member_id=318,
            name="Frank Green",
            email="frank.green@example.com",
            phone="555-201-2318",
            member_since=date(2018, 8, 1),
            unpaid_debts=Decimal("420.00"),
        ),
        MemberRecord(
            member_id=324,
            name="Grace Hill",
            email="grace.hill@example.com",
            phone="555-201-2324",
            member_since=date(2022, 2, 14),
            fraud_flag=True,
        ),
        MemberRecord(
            member_id=330,
            name="Henry Irwin",
            email="henry.irwin@example.com",
            phone="555-201-2330",
            member_since=date(2016, 5, 23),
        ),
        MemberRecord(
            member_id=336,
            name="Iris Jones",
            email="iris.jones@example.com",
            phone="555-201-2336",
            member_since=date(2023, 9, 5),
        ),
        MemberRecord(
            member_id=342,
            name="Jack Kim",
            email="jack.kim@example.com",
            phone="555-201-2342",
            member_since=date(2019, 12, 12),
        ),
        MemberRecord(
            member_id=348,
            name="Kara Lee",
            email="kara.lee@example.com",
            phone="555-201-2348",
            member_since=date(2024, 1, 20),
        ),
        MemberRecord(
            member_id=354,
            name="Liam Moore",
            email="liam.moore@example.com",
            phone="555-201-2354",
            member_since=date(2021, 10, 3),
        ),
        MemberRecord(
            member_id=360,
            name="María Núñez",
            email="maria.nunez@example.com",
            phone="555-201-2360",
            member_since=date(2020, 7, 27),
        ),
    )
}

# Eval profiles 900-912: each golden case gets member <profile> * 1000 + <case number>, and
# that member has the standing of its profile. A case from staff feedback uses the profile of
# the real member in the same way.
EVAL_MEMBER_BLOCK = 1000
EVAL_PROFILES = {
    record.member_id: record
    for record in (
        MemberRecord(
            member_id=900,
            name="Olivia Park",
            email="olivia.park@example.com",
            phone="555-209-0900",
            member_since=date(2018, 5, 14),
        ),
        MemberRecord(
            member_id=901,
            name="Noah Brooks",
            email="noah.brooks@example.com",
            phone="555-209-0901",
            member_since=date(2016, 9, 2),
        ),
        MemberRecord(
            member_id=902,
            name="Emma Shaw",
            email="emma.shaw@example.com",
            phone="555-209-0902",
            member_since=date(2012, 3, 27),
        ),
        MemberRecord(
            member_id=903,
            name="Liam Foster",
            email="liam.foster@example.com",
            phone="555-209-0903",
            member_since=date(2019, 11, 8),
            unpaid_debts=Decimal("420.00"),
        ),
        MemberRecord(
            member_id=904,
            name="Ava Reed",
            email="ava.reed@example.com",
            phone="555-209-0904",
            member_since=date(2026, 10, 1),
        ),
        MemberRecord(
            member_id=905,
            name="Ethan Cole",
            email="ethan.cole@example.com",
            phone="555-209-0905",
            member_since=date(2021, 2, 19),
            fraud_flag=True,
        ),
        MemberRecord(
            member_id=906,
            name="Lucía Romero",
            email="lucia.romero@example.com",
            phone="555-209-0906",
            member_since=date(2017, 6, 30),
        ),
        MemberRecord(
            member_id=907,
            name="Mateo Vargas",
            email="mateo.vargas@example.com",
            phone="555-209-0907",
            member_since=date(2020, 1, 15),
        ),
        MemberRecord(
            member_id=908,
            name="Sofía Herrera",
            email="sofia.herrera@example.com",
            phone="555-209-0908",
            member_since=date(2015, 8, 22),
        ),
        MemberRecord(
            member_id=909,
            name="Diego Castillo",
            email="diego.castillo@example.com",
            phone="555-209-0909",
            member_since=date(2022, 4, 11),
            unpaid_debts=Decimal("185.50"),
        ),
        MemberRecord(
            member_id=910,
            name="Valentina Ríos",
            email="valentina.rios@example.com",
            phone="555-209-0910",
            member_since=date(2019, 7, 3),
            fraud_flag=True,
        ),
        MemberRecord(
            member_id=911,
            name="Mia Turner",
            email="mia.turner@example.com",
            phone="555-209-0911",
            member_since=date(2023, 12, 5),
        ),
        MemberRecord(
            member_id=912,
            name="Lucas Bennett",
            email="lucas.bennett@example.com",
            phone="555-209-0912",
            member_since=date(2014, 10, 29),
        ),
    )
}


def find_member(member_id: int) -> MemberRecord | None:
    known = MEMBERS.get(member_id)
    if known is not None:
        return known
    profile_id = member_id // EVAL_MEMBER_BLOCK
    profile = EVAL_PROFILES.get(profile_id) or MEMBERS.get(profile_id)
    if profile is None:
        return EVAL_PROFILES.get(member_id)
    return profile.model_copy(update={"member_id": member_id})


def mask_name(name: str) -> str:
    return f"{name[0]}***"


def mask_email(email: str) -> str:
    local_part, domain = email.split("@", 1)
    top_level_domain = domain.rsplit(".", 1)[-1]
    return f"{local_part[0]}***@***.{top_level_domain}"


def mask_phone(phone: str) -> str:
    return f"***-***-**{phone[-VISIBLE_PHONE_DIGITS:]}"


def masked_profile(member_id: int) -> MemberProfile:
    record = find_member(member_id)
    if record is None:
        raise MemberNotFound()
    has_no_unpaid_debts = record.unpaid_debts == 0
    return MemberProfile(
        member_id=record.member_id,
        name=mask_name(record.name),
        email=mask_email(record.email),
        phone=mask_phone(record.phone),
        member_since=record.member_since,
        in_good_standing=has_no_unpaid_debts and not record.fraud_flag,
        unpaid_debts=record.unpaid_debts,
        fraud_flag=record.fraud_flag,
    )
