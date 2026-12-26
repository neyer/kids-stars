from .models import StarRequest
from .roles import family_for, is_family_admin, is_parent, kid_for


def roles(request):
    """Adds the user's family and role, and pending_request_count, to every template."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {
            "family": None,
            "is_parent": False,
            "is_family_admin": False,
            "own_kid": None,
            "pending_request_count": 0,
        }
    family = family_for(user)
    parent = is_parent(user)
    return {
        "family": family,
        "is_parent": parent,
        "is_family_admin": is_family_admin(user),
        "own_kid": kid_for(user),
        "pending_request_count": (
            StarRequest.objects.filter(kid__family=family, status=StarRequest.PENDING).count()
            if parent
            else 0
        ),
    }
