"""
Database models for the terminology service.
"""

from django.db import models
from django.core.exceptions import ValidationError
from typing import Optional, List
from datetime import date


class Refbook(models.Model):
    """
    Model representing a reference book (directory).
    """
    code = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Код",
        help_text="Уникальный код справочника"
    )
    name = models.CharField(
        max_length=300,
        verbose_name="Наименование",
        help_text="Наименование справочника"
    )
    description = models.TextField(
        blank=True,
        verbose_name="Описание",
        help_text="Описание справочника"
    )

    class Meta:
        verbose_name = "Справочник"
        verbose_name_plural = "Справочники"
        ordering = ['code']

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"

    def get_current_version(self, target_date: Optional[date] = None) -> Optional['RefbookVersion']:
        """
        Get the current version of the reference book.
        
        Args:
            target_date: The date to check against. If None, uses today's date.
            
        Returns:
            The current version or None if no version exists.
        """
        if target_date is None:
            target_date = date.today()
        
        versions = self.versions.filter(start_date__lte=target_date)
        if not versions.exists():
            return None
        
        return versions.order_by('-start_date').first()


class RefbookVersion(models.Model):
    """
    Model representing a version of a reference book.
    """
    refbook = models.ForeignKey(
        Refbook,
        on_delete=models.CASCADE,
        related_name='versions',
        verbose_name="Справочник"
    )
    version = models.CharField(
        max_length=50,
        verbose_name="Версия",
        help_text="Номер версии справочника"
    )
    start_date = models.DateField(
        verbose_name="Дата начала действия",
        help_text="Дата, с которой версия вступает в силу"
    )

    class Meta:
        verbose_name = "Версия справочника"
        verbose_name_plural = "Версии справочников"
        unique_together = [['refbook', 'version']]
        ordering = ['refbook', '-start_date']

    def __str__(self) -> str:
        return f"{self.refbook.code} - {self.version}"

    def clean(self) -> None:
        """
        Validate that no other version has the same start date for this refbook.
        """
        if RefbookVersion.objects.filter(
            refbook=self.refbook,
            start_date=self.start_date
        ).exclude(pk=self.pk).exists():
            raise ValidationError(
                f"У справочника {self.refbook.code} уже есть версия с датой начала {self.start_date}"
            )

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class RefbookElement(models.Model):
    """
    Model representing an element within a reference book version.
    """
    version = models.ForeignKey(
        RefbookVersion,
        on_delete=models.CASCADE,
        related_name='elements',
        verbose_name="Версия справочника"
    )
    code = models.CharField(
        max_length=100,
        verbose_name="Код элемента",
        help_text="Код элемента справочника"
    )
    value = models.CharField(
        max_length=300,
        verbose_name="Значение элемента",
        help_text="Значение элемента справочника"
    )

    class Meta:
        verbose_name = "Элемент справочника"
        verbose_name_plural = "Элементы справочников"
        unique_together = [['version', 'code']]
        ordering = ['version', 'code']

    def __str__(self) -> str:
        return f"{self.code} - {self.value}"
