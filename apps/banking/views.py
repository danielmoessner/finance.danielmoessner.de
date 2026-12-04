from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import CharField, Q
from django.db.models.functions import Cast
from django.shortcuts import HttpResponse
from django.views import generic

from apps.banking.models import Account, Category, Depot
from apps.banking.utils import (
    format_currency_amount_to_de,
    get_12_recent_months,
    get_latest_years,
)
from apps.core.functional import list_sort
from apps.core.mixins import TabContextMixin
from apps.users.mixins import GetUserMixin


class IndexView(GetUserMixin, TabContextMixin, generic.DetailView):
    template_name = "banking/index.j2"
    model = Depot
    object: Depot

    def get_object(self, _=None) -> Depot | None:
        return self.get_user().get_active_banking_depot()

    def get_context_data(self, **kwargs):
        context = super(IndexView, self).get_context_data(**kwargs)
        context["user"] = self.get_user()
        if self.tab == "stats":
            context["stats"] = self.object.get_stats()
        elif self.tab == "accounts":
            show_archived = self.request.GET.get("show_archived", False)
            context["show_archived"] = show_archived
            accounts = self.object.accounts.all()
            if not show_archived:
                accounts = accounts.filter(is_archived=False)
            context["accounts"] = accounts.select_related("bucket")
        elif self.tab == "budgets":
            categories = list(
                self.object.categories.filter(is_archived=False).exclude(
                    monthly_budget=None
                )
            )
            categories = list_sort(
                categories, lambda c: c.get_latest_years_sum(), reverse=True
            )
            months = get_12_recent_months()

            def format_eur(value):
                return f"{format_currency_amount_to_de(value)} €"

            category_averages = {
                category.pk: sum(
                    (category.get_month_amount(month) for month in months),
                    Decimal("0"),
                )
                / len(months)
                for category in categories
            }
            total_monthly_budget = sum(
                (category.monthly_budget or 0) for category in categories
            )
            total_available_budget = sum(
                (category.get_available_budget(months) or 0)
                for category in categories
            )
            total_average = sum(category_averages.values(), Decimal("0"))
            month_totals = [
                sum(category.get_month_amount(month) for category in categories)
                for month in months
            ]

            context["categories"] = categories
            context["category_averages"] = {
                category_id: format_eur(average)
                for category_id, average in category_averages.items()
            }
            context["months"] = months
            context["budget_totals"] = {
                "monthly_budget": format_eur(total_monthly_budget),
                "available_budget": format_eur(total_available_budget),
                "average": format_eur(total_average),
                "months": [format_eur(total) for total in month_totals],
            }
        elif self.tab == "categories":
            show_archived = self.request.GET.get("show_archived", False)
            categories = self.object.categories.all()
            if not show_archived:
                categories = categories.filter(is_archived=False)
            categories = list_sort(
                list(categories), lambda c: c.get_latest_years_sum(), reverse=True
            )
            context["categories"] = categories
            context["years"] = get_latest_years(5)
        elif self.tab == "charts":
            context["accounts"] = self.object.accounts.order_by("name")
            context["categories"] = self.object.categories.order_by("name")
        elif self.tab == "statements":
            context["statements"] = self.object.get_statements()
        return context


class AccountView(GetUserMixin, TabContextMixin, generic.DetailView):
    template_name = "banking/account.j2"
    model = Account
    object: Account

    def get_queryset(self):
        return Account.objects.filter(
            depot__in=self.get_user().banking_depots.all()
        ).select_related("comdirect_import", "csv_import")

    def get_show(self) -> int:
        show = self.request.GET.get("show", 30)
        return int(show)

    def get_context_show(self, show: int, changes_count: int) -> str | None:
        if show >= changes_count:
            return None
        return str(show + 100)

    def get_context_data(self, **kwargs):
        context = super(AccountView, self).get_context_data(**kwargs)
        context["account"] = self.object
        context["import"] = self.object.get_import()
        if self.tab == "stats":
            context["stats"] = self.object.get_stats()
        if self.tab == "changes":
            show = self.get_show()
            search_query = self.request.GET.get("q", "").strip()
            changes = self.object.changes.order_by("-date", "-pk").select_related(
                "category"
            )
            if search_query:
                changes = changes.annotate(
                    amount_text=Cast("change", output_field=CharField())
                ).filter(
                    Q(category__name__icontains=search_query)
                    | Q(description__icontains=search_query)
                    | Q(amount_text__icontains=search_query)
                )
            changes_count = changes.count()
            context["changes"] = list(changes[:show])
            context["search_query"] = search_query
            context["show"] = self.get_context_show(show, changes_count)
        if self.tab == "import" and hasattr(self.object, "comdirect_import"):
            context["import_type"] = "comdirect"
            comdirect_import = self.object.comdirect_import
            assert comdirect_import is not None
            context["changes"] = list(
                comdirect_import.changes.filter(
                    linked_change=None, is_deleted=False
                ).order_by("-date", "-pk")
            )
        if self.tab == "import" and hasattr(self.object, "csv_import"):
            context["import_type"] = "csv"
            context["changes"] = []
        return context


class CategoryView(GetUserMixin, TabContextMixin, generic.DetailView):
    template_name = "banking/category.j2"
    model = Category
    object: Category

    def get_queryset(self):
        return Category.objects.filter(depot__in=self.get_user().banking_depots.all())

    def get_context_data(self, **kwargs):
        context = super(CategoryView, self).get_context_data(**kwargs)
        context["depot"] = self.object.depot
        context["category"] = self.object
        context["stats"] = self.object.get_stats()
        context["changes"] = self.object.changes.order_by(
            "-date", "-pk"
        ).select_related("account")
        return context


@login_required
def store(request, key, value):
    request.session["banking"] = request.session.get("banking", {})
    request.session["banking"][key] = value
    return HttpResponse("OK")
