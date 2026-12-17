
"""
BU4 Product Catalogue

Source: Public BU4 website.
Prices are intentionally excluded.
Only verified public product information is stored.
"""

PRODUCT_CATALOGUE = {

    "bu_dodo": {
        "name": "BU Dodo",
        "category": "Low Speed Electric Scooter",
        "availability_status": "listed",
        "colours": [
            "Blue",
            "Diamond Sky",
            "Metallic Green",
            "Midnight Black"
        ],
        "source_url": "https://bu4auto.com/product/bu-dodo/",
        "verified_specifications": {}
    },

    "bu_star": {
        "name": "BU Star",
        "category": "Low Speed Electric Scooter",
        "availability_status": "listed",
        "colours": [
            "Midnight Black",
            "Nevy Blue",
            "Phoenix Red",
            "Pure White",
            "Silver Blue",
            "Sky Blue",
            "Space Grey"
        ],
        "source_url": "https://bu4auto.com/product/bu-star/",
        "verified_specifications": {}
    },

    "bu_shine": {
        "name": "BU Shine",
        "category": "Low Speed Electric Scooter",
        "availability_status": "listed",
        "colours": [
            "Arden Blue",
            "Diamond Sky",
            "Java Green",
            "Lava Orange",
            "Light Grey",
            "Lime Yellow",
            "Midnight Black",
            "Phoenix Red",
            "Pure White",
            "Space Grey"
        ],
        "source_url": "https://bu4auto.com/product/bu-shine/",
        "verified_specifications": {}
    },

    "phoenix": {
        "name": "Phoenix",
        "category": "High Speed Electric Scooter",
        "availability_status": "listed",
        "colours": [
            "Apple Green",
            "Ferrari Red",
            "Glitter Orange",
            "Silver Blue"
        ],
        "source_url": "https://bu4auto.com/product/phoenix/",
        "verified_specifications": {}
    },

    "uron": {
        "name": "URON",
        "category": "Electric Motorcycle",
        "availability_status": "upcoming",
        "colours": [],
        "source_url": "https://bu4auto.com/bu4-uron/",
        "verified_specifications": {}
    }

}


def get_all_products():

    return list(PRODUCT_CATALOGUE.values())


def get_available_products():

    return [
        product
        for product in PRODUCT_CATALOGUE.values()
        if product["availability_status"] == "listed"
    ]


def get_product_by_name(product_name: str):

    if not product_name:
        return None

    search_name = product_name.strip().lower()

    for product in PRODUCT_CATALOGUE.values():

        if product["name"].lower() == search_name:
            return product

    return None


def search_products(query: str):

    if not query:
        return []

    query = query.lower()

    results = []

    for product in PRODUCT_CATALOGUE.values():

        searchable_text = (
            product["name"] + " " +
            product["category"] + " " +
            " ".join(product["colours"])
        ).lower()

        if query in searchable_text:
            results.append(product)

    return results


def get_catalogue_for_ai():

    products = []

    for product in get_all_products():

        products.append({
            "name": product["name"],
            "category": product["category"],
            "availability_status": product["availability_status"],
            "colours": product["colours"],
            "verified_specifications": product[
                "verified_specifications"
            ]
        })

    return products
