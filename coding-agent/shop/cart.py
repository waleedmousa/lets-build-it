def total(prices, discount_percent):
    """Sum the prices, then take the discount off."""
    subtotal = sum(prices)
    return subtotal - discount_percent
