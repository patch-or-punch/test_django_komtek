"""
Serializers for the terminology service API.
"""

from rest_framework import serializers
from .models import Refbook, RefbookVersion, RefbookElement
from datetime import date
from typing import Dict, Any, Optional


class RefbookListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing reference books.
    """
    class Meta:
        model = Refbook
        fields = ['id', 'code', 'name']


class RefbookDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed reference book information.
    """
    class Meta:
        model = Refbook
        fields = ['id', 'code', 'name', 'description']


class RefbookVersionSerializer(serializers.ModelSerializer):
    """
    Serializer for reference book versions.
    """
    class Meta:
        model = RefbookVersion
        fields = ['id', 'refbook', 'version', 'start_date']


class RefbookElementSerializer(serializers.ModelSerializer):
    """
    Serializer for reference book elements.
    """
    class Meta:
        model = RefbookElement
        fields = ['id', 'version', 'code', 'value']


class ElementResponseSerializer(serializers.Serializer):
    """
    Serializer for element response in API.
    """
    code = serializers.CharField()
    value = serializers.CharField()


class RefbookResponseSerializer(serializers.Serializer):
    """
    Serializer for refbook list response.
    """
    refbooks = RefbookListSerializer(many=True)


class ElementsResponseSerializer(serializers.Serializer):
    """
    Serializer for elements list response.
    """
    elements = ElementResponseSerializer(many=True)


class ValidationResponseSerializer(serializers.Serializer):
    """
    Serializer for validation response.
    """
    valid = serializers.BooleanField()
    message = serializers.CharField()
