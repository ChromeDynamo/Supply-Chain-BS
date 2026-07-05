from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Council, Project, Package, Contractor, Bid, Contract, UserProfile, ProjectTeam


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'
    readonly_fields = ('created_at', 'updated_at')


class CustomUserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_role', 'get_organization', 'is_active',
                    'date_joined')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'profile__role')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'profile__organization')

    actions = ['approve_accounts', 'deactivate_accounts']

    def get_role(self, obj):
        """Get user role from profile"""
        if hasattr(obj, 'profile'):
            return obj.profile.get_role_display()
        return '-'

    get_role.short_description = 'Role'

    def get_organization(self, obj):
        """Get organization from profile"""
        if hasattr(obj, 'profile'):
            return obj.profile.organization or '-'
        return '-'

    get_organization.short_description = 'Organization'

    def approve_accounts(self, request, queryset):
        """Approve selected user accounts"""
        updated = queryset.filter(is_active=False).update(is_active=True)
        self.message_user(request, f'{updated} account(s) have been approved and activated.')

    approve_accounts.short_description = "✅ Approve selected accounts"

    def deactivate_accounts(self, request, queryset):
        """Deactivate selected user accounts"""
        # Don't deactivate superusers or staff
        updated = queryset.filter(is_active=True, is_superuser=False, is_staff=False).update(is_active=False)
        self.message_user(request, f'{updated} account(s) have been deactivated.')

    deactivate_accounts.short_description = "❌ Deactivate selected accounts"


# Unregister the default User admin and register our custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'organization', 'phone', 'created_at', 'is_account_active')
    list_filter = ('role', 'created_at')
    search_fields = ('user__username', 'user__email', 'organization')
    readonly_fields = ('created_at', 'updated_at')

    def is_account_active(self, obj):
        """Show if the associated user account is active"""
        return obj.user.is_active

    is_account_active.boolean = True
    is_account_active.short_description = 'Account Active'


class CouncilAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact', 'contact_email', 'created_at')
    search_fields = ('name', 'contact')
    prepopulated_fields = {"slug": ("name",)}


class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'council', 'budget', 'status', 'started_at', 'created_at')
    list_filter = ('council', 'status', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('started_at',)


class PackageAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'budget', 'status', 'created_at')
    list_filter = ('status', 'project__council', 'created_at')
    search_fields = ('title', 'description', 'project__title')
    readonly_fields = ('created_at', 'updated_at')


class ContractorAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialization', 'contact', 'contact_email', 'phone')
    search_fields = ('name', 'specialization', 'contact')
    prepopulated_fields = {"slug": ("name",)}


class BidAdmin(admin.ModelAdmin):
    list_display = ('contractor', 'package', 'bid_amount', 'status', 'submitted_at')
    list_filter = ('status', 'submitted_at', 'package__project__council')
    search_fields = ('contractor__name', 'package__title', 'proposal')
    readonly_fields = ('submitted_at', 'reviewed_at')

    actions = ['accept_bids', 'reject_bids']

    def accept_bids(self, request, queryset):
        """Accept selected bids and create contracts"""
        accepted_count = 0
        for bid in queryset.filter(status='pending'):
            # Check if package already has an accepted bid
            if not bid.package.bids.filter(status='accepted').exists():
                bid.status = 'accepted'
                bid.reviewed_at = timezone.now()
                bid.save()

                # Create contract
                Contract.objects.create(
                    bid=bid,
                    package=bid.package,
                    contractor=bid.contractor,
                    contract_amount=bid.bid_amount
                )

                # Update package status
                bid.package.status = 'awarded'
                bid.package.save()

                accepted_count += 1

        self.message_user(request, f'{accepted_count} bid(s) accepted and contract(s) created.')

    accept_bids.short_description = "✅ Accept selected bids and create contracts"

    def reject_bids(self, request, queryset):
        """Reject selected bids"""
        updated = queryset.filter(status='pending').update(
            status='rejected',
            reviewed_at=timezone.now()
        )
        self.message_user(request, f'{updated} bid(s) rejected.')

    reject_bids.short_description = "❌ Reject selected bids"


class ContractAdmin(admin.ModelAdmin):
    list_display = ('contractor', 'package', 'contract_amount', 'status', 'signed_at')
    list_filter = ('status', 'signed_at', 'package__project__council')
    search_fields = ('contractor__name', 'package__title')
    readonly_fields = ('bid', 'signed_at', 'completed_at')


class ProjectTeamAdmin(admin.ModelAdmin):
    list_display = ('project', 'team_size', 'get_total_value', 'created_at')
    readonly_fields = ('created_at', 'updated_at')

    def get_total_value(self, obj):
        """Display total contracts value"""
        return f"£{obj.get_total_contracts_value():,.0f}"

    get_total_value.short_description = 'Total Contract Value'

    def team_size(self, obj):
        """Display team size"""
        return obj.team_size()

    team_size.short_description = 'Team Members'


admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(Council, CouncilAdmin)
admin.site.register(Project, ProjectAdmin)
admin.site.register(Package, PackageAdmin)
admin.site.register(Contractor, ContractorAdmin)
admin.site.register(Bid, BidAdmin)
admin.site.register(Contract, ContractAdmin)
admin.site.register(ProjectTeam, ProjectTeamAdmin)