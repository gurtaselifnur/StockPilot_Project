from .roles import MANAGER, PURCHASING, WAREHOUSE, has_role


def roles(request):
    """Tell the templates which menu items the current user may see."""
    user = request.user
    return {
        'is_warehouse': has_role(user, WAREHOUSE),
        'is_purchasing': has_role(user, PURCHASING),
        'is_manager': has_role(user, MANAGER),
    }
