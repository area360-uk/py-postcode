from postcode import is_valid, parse, to_outcode

# Quickly sanity-check a postcode.
print(is_valid("SW1A 2AA"))

# Extract the outward code.
print(to_outcode("SW1A 2AA"))

# Parse a postcode to access its different parts.
postcode = parse("Sw1a 2AA")
print(postcode)
