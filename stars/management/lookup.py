"""Finding families and kids named on the command line."""

from django.core.management.base import CommandError

from stars.models import Family, Kid


def add_family_argument(parser):
    parser.add_argument("--family", help="Family name (only needed if it's ambiguous)")


def find_family(name=None):
    families = Family.objects.all()
    if name:
        families = families.filter(name__iexact=name)
    found = list(families[:2])
    if not found:
        raise CommandError(f"No family named {name!r}." if name else "There are no families yet.")
    if len(found) > 1:
        raise CommandError("There's more than one family; say which with --family.")
    return found[0]


def find_kid(name, family_name=None):
    kids = Kid.objects.filter(name__iexact=name)
    if family_name:
        kids = kids.filter(family=find_family(family_name))
    found = list(kids[:2])
    if not found:
        raise CommandError(f"No kid named {name!r}.")
    if len(found) > 1:
        raise CommandError(f"More than one family has a kid named {name!r}; say which with --family.")
    return found[0]
