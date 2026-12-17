
from app.messenger import get_page_access_token


BU4_PAGE_ID = "1321208531075672"
ATOZ_PAGE_ID = "1381796928342964"

print("========== PAGE TOKEN ROUTER TEST ==========")

# Test BU4 Page
try:
    bu4_token = get_page_access_token(BU4_PAGE_ID)

    assert bu4_token

    print("BU4 AUTO Arambagh: PASS")

except Exception as error:
    print("BU4 AUTO Arambagh: FAILED")
    print("Error:", error)


# Test ATOZ Page
try:
    atoz_token = get_page_access_token(ATOZ_PAGE_ID)

    assert atoz_token

    print("ATOZ Auto Hub: PASS")

except Exception as error:
    print("ATOZ Auto Hub: FAILED")
    print("Error:", error)


print("\nTOKEN ROUTER TEST COMPLETED")
