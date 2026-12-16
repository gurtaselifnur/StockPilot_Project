WAREHOUSE = 'Depo Personeli'
PURCHASING = 'Satın Alma Sorumlusu'
MANAGER = 'Yönetici'


def has_role(user, *roles):
    """Kullanıcı verilen rollerden birine sahip mi? Yönetici her şeye erişir."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    allowed = set(roles) | {MANAGER}
    return user.groups.filter(name__in=allowed).exists()