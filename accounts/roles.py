WAREHOUSE = 'Warehouse Staff'
PURCHASING = 'Purchasing Officer'
MANAGER = 'Manager'


def has_role(user, *roles):
    """Return True if the user has one of the given roles. A Manager can access everything."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    allowed = set(roles) | {MANAGER}
    return user.groups.filter(name__in=allowed).exists()
