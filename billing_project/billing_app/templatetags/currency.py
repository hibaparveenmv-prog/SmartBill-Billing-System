from django import template

register = template.Library()

@register.filter
def indian_currency(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value

    integer, decimal = f"{value:.2f}".split(".")

    if len(integer) > 3:
        last3 = integer[-3:]
        rest = integer[:-3]

        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]

        if rest:
            groups.insert(0, rest)

        integer = ",".join(groups) + "," + last3

    return f"₹{integer}.{decimal}"