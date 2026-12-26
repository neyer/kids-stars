"""Who is allowed to do what.

Everyone belongs to at most one family, and only ever sees that family.

A user linked to a Kid is a kid: they can view their family's pages and request
stars for themselves. A user with a Membership is a parent and can change
balances and approve requests; if the membership has is_admin set, they can
also add kids to the family. A user with neither can't see anything.

Being a superuser grants nothing here: it only opens the separate admin site.
"""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import HttpResponseForbidden
from django.shortcuts import render

from .models import Kid, Membership


def kid_for(user):
    """The Kid linked to this user, or None."""
    if not user.is_authenticated:
        return None
    try:
        return user.kid
    except Kid.DoesNotExist:
        return None


def membership_for(user):
    """The user's Membership if they're an adult in a family, or None."""
    if not user.is_authenticated or kid_for(user) is not None:
        return None
    try:
        return user.membership
    except Membership.DoesNotExist:
        return None


def family_for(user):
    """The Family this user belongs to, or None."""
    member = kid_for(user) or membership_for(user)
    return member.family if member else None


def is_parent(user):
    return membership_for(user) is not None


def is_family_admin(user):
    membership = membership_for(user)
    return membership is not None and membership.is_admin


def family_required(view):
    """Requires a login that belongs to a family, and sets request.family."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        request.family = family_for(request.user)
        if request.family is None:
            return render(request, "stars/no_family.html", status=403)
        return view(request, *args, **kwargs)

    return wrapper


def parent_required(view):
    @family_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_parent(request.user):
            return HttpResponseForbidden("Only parents can do that.")
        return view(request, *args, **kwargs)

    return wrapper


def family_admin_required(view):
    @family_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_family_admin(request.user):
            return HttpResponseForbidden("Only family admins can do that.")
        return view(request, *args, **kwargs)

    return wrapper
