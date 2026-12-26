from django.contrib import admin, messages

from .models import ApiToken, Family, Kid, Membership, QuickAction, StarRequest, StarTransaction


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 1


class KidInline(admin.TabularInline):
    model = Kid
    extra = 1
    raw_id_fields = ("user",)


class QuickActionInline(admin.TabularInline):
    model = QuickAction
    extra = 1


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    inlines = [MembershipInline, KidInline, QuickActionInline]


@admin.register(Kid)
class KidAdmin(admin.ModelAdmin):
    list_display = ("name", "family", "order", "balance", "user")
    list_filter = ("family",)
    raw_id_fields = ("user",)


@admin.register(QuickAction)
class QuickActionAdmin(admin.ModelAdmin):
    list_display = ("label", "family", "delta", "order")
    list_filter = ("family",)


@admin.register(StarTransaction)
class StarTransactionAdmin(admin.ModelAdmin):
    list_display = ("kid", "delta", "reason", "created_at")
    list_filter = ("kid__family", "kid")


@admin.register(StarRequest)
class StarRequestAdmin(admin.ModelAdmin):
    list_display = ("kid", "delta", "reason", "status", "created_at", "decided_by")
    list_filter = ("status", "kid__family", "kid")


@admin.register(ApiToken)
class ApiTokenAdmin(admin.ModelAdmin):
    list_display = ("name", "family", "prefix", "active", "created_at", "last_used_at")
    fields = ("name", "family", "active")

    def save_model(self, request, obj, form, change):
        if not change:
            key = obj.set_new_key()
            messages.warning(
                request, f"API key for {obj.name}: {key} (copy it now; it won't be shown again)"
            )
        super().save_model(request, obj, form, change)
