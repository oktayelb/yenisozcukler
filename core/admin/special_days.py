from django.contrib import admin
from django.utils.formats import date_format
from django.utils.html import format_html

from kutlak.models import SpecialDaySetting
from kutlak.special_days import SPECIAL_DAYS, SPECIAL_DAYS_BY_SLUG, get_period, get_special_day


@admin.register(SpecialDaySetting)
class SpecialDaySettingAdmin(admin.ModelAdmin):
    list_display = ('name', 'period', 'is_live', 'is_shown', 'preview')
    list_display_links = None
    list_editable = ('is_shown',)
    readonly_fields = ('slug',)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).filter(slug__in=SPECIAL_DAYS_BY_SLUG)

    def changelist_view(self, request, extra_context=None):
        settings = [SpecialDaySetting(slug=special_day['slug']) for special_day in SPECIAL_DAYS]
        SpecialDaySetting.objects.bulk_create(settings, ignore_conflicts=True)
        return super().changelist_view(request, extra_context)

    @admin.display(description='Gün')
    def name(self, setting):
        return SPECIAL_DAYS_BY_SLUG[setting.slug]['name']

    @admin.display(description='Sıradaki tarih')
    def period(self, setting):
        period = get_period(SPECIAL_DAYS_BY_SLUG[setting.slug])
        if period is None:
            return '-'
        first_day, last_day = period
        if first_day == last_day:
            return date_format(first_day, 'j F Y')
        return f"{date_format(first_day, 'j F')} – {date_format(last_day, 'j F Y')}"

    @admin.display(description='Yayında', boolean=True)
    def is_live(self, setting):
        special_day = get_special_day()
        return special_day is not None and special_day['slug'] == setting.slug

    @admin.display(description='Önizleme')
    def preview(self, setting):
        return format_html('<a href="/?kutlama={}" target="_blank">Göster</a>', setting.slug)
