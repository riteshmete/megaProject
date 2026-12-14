"""The hand-checked list of laws OpenLaw may suggest, with links to their official text.

The AI may only pick laws from this list, using the short ids below. It can't make up a law
or a link: anything it sends that isn't in this list is thrown away.

Every link was opened and checked on India Code (indiacode.gov.in), the government's official
site for Central Acts, on 14 December 2026. To add a law: find it on indiacode.gov.in, open
its page, and copy that page's address.
"""

INDIA_CODE = "https://indiacode.gov.in/act/"

# id -> (official name, what it is about (shown to the AI), official link)
LAWS = {
    "contract_act": (
        "The Indian Contract Act, 1872",
        "general rules for all agreements: offer, consent, payment, breach, damages, penalties, guarantees, bailment",
        INDIA_CODE + "0e782442-f035-4d53-aace-81b1552a8cf2",
    ),
    "specific_relief_act": (
        "The Specific Relief Act, 1963",
        "court orders to make a party do what the contract says, injunctions",
        INDIA_CODE + "e0a1c7bb-8bed-47d7-a0b6-9fd3c8a3944c",
    ),
    "arbitration_act": (
        "The Arbitration and Conciliation Act, 1996",
        "arbitration clauses, settling disputes outside court",
        INDIA_CODE + "51601006-0e76-4a81-83ce-739f3a021112",
    ),
    "it_act": (
        "The Information Technology Act, 2000",
        "electronic records and signatures, computer systems, data security",
        INDIA_CODE + "d41fe391-b9c0-40b1-afdc-ad034c7ac62f",
    ),
    "data_protection_act": (
        "The Digital Personal Data Protection Act, 2023",
        "personal data of individuals (names, contact details...): consent, privacy policies. NOT business secrets or confidential company information",
        INDIA_CODE + "c058fa9f-eaf0-4ca3-98f1-3443b087bca9",
    ),
    "transfer_of_property_act": (
        "The Transfer of Property Act, 1882",
        "leases of land, houses and flats (immovable property): rights and duties of landlord and tenant, sale and mortgage of such property. NOT leases of equipment or goods",
        INDIA_CODE + "2b436b95-ae89-4c5f-ab70-3d5ef5ffd8e8",
    ),
    "registration_act": (
        "The Registration Act, 1908",
        "which documents about land, houses and flats must be registered, e.g. leases of such property longer than one year. NOT equipment or service agreements",
        INDIA_CODE + "1930ffdb-10f3-4d71-bc42-f91303dae14e",
    ),
    "stamp_act": (
        "The Indian Stamp Act, 1899",
        "stamp duty on agreements, leases and other documents",
        INDIA_CODE + "445b5e9e-e4c5-4973-8bef-c9e057d57d5f",
    ),
    "hindu_marriage_act": (
        "The Hindu Marriage Act, 1955",
        "Hindu marriage and divorce, including divorce by mutual consent, maintenance, custody of children",
        INDIA_CODE + "33e4083a-e967-4091-b91f-915b4d3f95a8",
    ),
    "family_courts_act": (
        "The Family Courts Act, 1984",
        "family courts, which hear divorce, maintenance and custody cases",
        INDIA_CODE + "8f5c7a57-7f5a-4e35-b2f2-fa0cf56947fe",
    ),
    "copyright_act": (
        "The Copyright Act, 1957",
        "who owns creative work, written work and software code: assigning or licensing it",
        INDIA_CODE + "6b893162-631a-453b-a7b9-89685716889b",
    ),
    "consumer_protection_act": (
        "The Consumer Protection Act, 2019",
        "rights of individual consumers buying goods or services for personal use: unfair contract terms, complaints",
        INDIA_CODE + "1b6c1754-47b1-411e-9607-1712a9caf368",
    ),
    "code_on_wages": (
        "The Code on Wages, 2019",
        "wages and salary, minimum wages, timely payment, deductions from pay, bonus",
        INDIA_CODE + "77a51a9b-c4c0-455c-809c-13d2efb3c8e5",
    ),
}

MAX_LAWS = 6   # show only the most relevant few


def laws_for_ai() -> str:
    """The list as the AI sees it: one law per line, "id: name - what it is about"."""
    return "\n".join(f"{law_id}: {name} - {about}" for law_id, (name, about, url) in LAWS.items())


def keep_known_laws(suggestions: list) -> list:
    """Drops any law the AI made up, adds the official name and link, and keeps at most MAX_LAWS."""
    checked = []
    for suggestion in suggestions:
        if suggestion.law_id not in LAWS:
            continue
        name, about, url = LAWS[suggestion.law_id]
        suggestion.name = name
        suggestion.url = url
        checked.append(suggestion)
    return checked[:MAX_LAWS]
