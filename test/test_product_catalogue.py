
from app.services.product_catalogue import (
    get_all_products,
    get_available_products,
    get_product_by_name,
    search_products
)


print("\n========== ALL PRODUCTS ==========")

for product in get_all_products():
    print(product["name"], "-", product["availability_status"])


print("\n========== AVAILABLE PRODUCTS ==========")

for product in get_available_products():
    print(product["name"])


print("\n========== PRODUCT SEARCH ==========")

result = get_product_by_name("BU Star")
print(result)


print("\n========== COLOUR SEARCH ==========")

results = search_products("Midnight Black")

for product in results:
    print(product["name"], "-", "Midnight Black")
