"""
Admin interface configuration for the terminology service.
"""

from django.contrib import admin
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.html import format_html
from django.db.models import Q
from .models import Refbook, RefbookVersion, RefbookElement


class RefbookElementInline(admin.TabularInline):
    """Inline admin for elements within a version."""
    model = RefbookElement
    extra = 1
    fields = ['code', 'value']
    verbose_name = "Элемент справочника"
    verbose_name_plural = "Элементы справочника"


class RefbookVersionInline(admin.TabularInline):
    """Inline admin for versions within a refbook."""
    model = RefbookVersion
    extra = 1
    fields = ['version', 'start_date']
    verbose_name = "Версия справочника"
    verbose_name_plural = "Версии справочника"
    show_change_link = True


@admin.register(Refbook)
class RefbookAdmin(admin.ModelAdmin):
    """Admin interface for Refbook model."""
    list_display = ['id', 'code', 'name', 'get_current_version_display', 'get_start_date_display']
    list_display_links = ['id', 'code', 'name']
    search_fields = ['code', 'name']
    inlines = [RefbookVersionInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('code', 'name', 'description')
        }),
    )
    
    def get_current_version_display(self, obj: Refbook) -> str:
        """Display current version in list view."""
        current_version = obj.get_current_version()
        if current_version:
            return current_version.version
        return "—"
    get_current_version_display.short_description = "Текущая версия"
    
    def get_start_date_display(self, obj: Refbook) -> str:
        """Display start date of current version."""
        current_version = obj.get_current_version()
        if current_version:
            return current_version.start_date.strftime("%d.%m.%Y")
        return "—"
    get_start_date_display.short_description = "Дата начала действия версии"


@admin.register(RefbookVersion)
class RefbookVersionAdmin(admin.ModelAdmin):
    """Admin interface for RefbookVersion model."""
    list_display = ['refbook_code', 'refbook_name', 'version', 'start_date']
    list_filter = ['refbook', 'start_date']
    search_fields = ['refbook__code', 'refbook__name', 'version']
    inlines = [RefbookElementInline]
    
    fieldsets = (
        ('Информация о версии', {
            'fields': ('refbook', 'version', 'start_date')
        }),
    )
    
    def refbook_code(self, obj: RefbookVersion) -> str:
        """Display refbook code."""
        return obj.refbook.code
    refbook_code.short_description = "Код справочника"
    refbook_code.admin_order_field = 'refbook__code'
    
    def refbook_name(self, obj: RefbookVersion) -> str:
        """Display refbook name."""
        return obj.refbook.name
    refbook_name.short_description = "Наименование справочника"
    refbook_name.admin_order_field = 'refbook__name'


@admin.register(RefbookElement)
class RefbookElementAdmin(admin.ModelAdmin):
    """Admin interface for RefbookElement model."""
    list_display = ['version_display', 'code', 'value']
    list_filter = ['version__refbook', 'version']
    search_fields = ['code', 'value']
    
    fieldsets = (
        ('Информация об элементе', {
            'fields': ('version', 'code', 'value')
        }),
    )
    
    def version_display(self, obj: RefbookElement) -> str:
        """Display version information."""
        return f"{obj.version.refbook.code} - {obj.version.version}"
    version_display.short_description = "Версия"
    version_display.admin_order_field = 'version__version'
