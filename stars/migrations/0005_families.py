import django.db.models.deletion
import django.db.models.functions.text
from django.conf import settings
from django.db import migrations, models


def create_first_family(apps, schema_editor):
    """Puts everything that existed before families into one family.

    Until now every account not linked to a kid was a full parent, so each of
    those becomes an admin of that family.
    """
    Family = apps.get_model("stars", "Family")
    Membership = apps.get_model("stars", "Membership")
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    owned = [apps.get_model("stars", name) for name in ("Kid", "QuickAction", "ApiToken")]

    adults = User.objects.filter(kid__isnull=True)
    if not adults.exists() and not any(model.objects.exists() for model in owned):
        return
    family = Family.objects.create(name="Our family")
    for model in owned:
        model.objects.update(family=family)
    for user in adults:
        Membership.objects.create(family=family, user=user, is_admin=True)


def family_key(related_name, **kwargs):
    return models.ForeignKey(
        on_delete=django.db.models.deletion.CASCADE,
        related_name=related_name,
        to="stars.family",
        **kwargs,
    )


OWNED = [("kid", "kids"), ("quickaction", "quick_actions"), ("apitoken", "api_tokens")]


class Migration(migrations.Migration):

    dependencies = [
        ("stars", "0004_kid_logins_requests_api_tokens"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Family",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["name"], "verbose_name_plural": "families"},
        ),
        migrations.CreateModel(
            name="Membership",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("is_admin", models.BooleanField(default=False, help_text="Can add kids to this family", verbose_name="family admin")),
                ("family", family_key("memberships")),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="membership", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["user__username"]},
        ),
        *[migrations.AddField(model, "family", family_key(name, null=True)) for model, name in OWNED],
        migrations.RunPython(create_first_family, migrations.RunPython.noop),
        *[migrations.AlterField(model, "family", family_key(name)) for model, name in OWNED],
        migrations.AlterField("kid", "name", models.CharField(max_length=100)),
        migrations.AddConstraint(
            "kid",
            models.UniqueConstraint(
                models.F("family"),
                django.db.models.functions.text.Lower("name"),
                name="unique_kid_name_in_family",
                violation_error_message="This family already has a kid with that name.",
            ),
        ),
    ]
