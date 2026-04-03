"""
API views for the terminology service.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from datetime import datetime, date
from typing import Optional, Dict, Any

from .models import Refbook, RefbookVersion, RefbookElement
from .serializers import (
    RefbookListSerializer,
    ElementResponseSerializer,
    ElementsResponseSerializer
)


class RefbookListView(APIView):
    """
    API endpoint to get list of reference books.
    
    GET /api/refbooks/ - Returns all refbooks
    GET /api/refbooks/?date=2022-10-01 - Returns refbooks active on specified date
    """
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'date',
                openapi.IN_QUERY,
                description="Дата начала действия в формате ГГГГ-ММ-ДД",
                type=openapi.TYPE_STRING,
                format='date',
                required=False
            )
        ],
        responses={
            200: openapi.Response(
                description="Успешный ответ",
                examples={
                    "application/json": {
                        "refbooks": [
                            {
                                "id": 1,
                                "code": "MS1",
                                "name": "Специальности медицинских работников"
                            }
                        ]
                    }
                }
            ),
            400: "Неверный формат даты"
        },
        operation_description="Получение списка справочников. "
                              "Если указана дата, возвращаются справочники, "
                              "имеющие версии с датой начала не позже указанной."
    )
    def get(self, request) -> Response:
        """
        Handle GET request to retrieve list of reference books.
        
        Args:
            request: HTTP request object with optional 'date' parameter
            
        Returns:
            Response with list of reference books
        """
        date_param = request.query_params.get('date')
        
        queryset = Refbook.objects.all()
        
        if date_param:
            try:
                target_date = datetime.strptime(date_param, '%Y-%m-%d').date()
            except ValueError:
                return Response(
                    {"error": "Invalid date format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Filter refbooks that have versions active on the given date
            queryset = queryset.filter(
                versions__start_date__lte=target_date
            ).distinct()
        
        serializer = RefbookListSerializer(queryset, many=True)
        return Response({"refbooks": serializer.data})


class RefbookElementsView(APIView):
    """
    API endpoint to get elements of a specific reference book.
    """

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'version',
                openapi.IN_QUERY,
                description="Версия справочника (например: 1.0)",
                type=openapi.TYPE_STRING,
                required=False
            )
        ],
        responses={
            200: ElementsResponseSerializer,
            404: "Not Found - Refbook or version not found",
            400: "Bad Request - Invalid version"
        },
        operation_description="Получение элементов заданного справочника. "
                                "Если версия не указана, возвращаются элементы текущей версии. "
                                "Текущей является та версия, дата начала действия которой "
                                "позже всех остальных версий данного справочника, "
                                "но не позже текущей даты."
    )
    def get(self, request, id: int) -> Response:
        """
        Handle GET request to retrieve elements of a reference book.
        
        Args:
            request: HTTP request object with optional 'version' parameter
            id: Reference book ID
            
        Returns:
            Response with list of elements
        """
        try:
            refbook = Refbook.objects.get(id=id)
        except Refbook.DoesNotExist:
            return Response(
                {"error": "Refbook not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        version_param = request.query_params.get('version')
        
        if version_param:
            try:
                version = RefbookVersion.objects.get(
                    refbook=refbook,
                    version=version_param
                )
            except RefbookVersion.DoesNotExist:
                return Response(
                    {"error": f"Version '{version_param}' not found for this refbook"},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            version = refbook.get_current_version()
            if not version:
                return Response(
                    {"error": "No active version found for this refbook"},
                    status=status.HTTP_404_NOT_FOUND  # Исправлено: возвращаем 404
                )
        
        elements = version.elements.all()
        serializer = ElementResponseSerializer(elements, many=True)
        return Response({"elements": serializer.data})


class CheckElementView(APIView):
    """
    API endpoint to validate if an element exists in a reference book version.
    
    GET /api/refbooks/1/check_element/?code=1&value=Врач-терапевт
    GET /api/refbooks/1/check_element/?code=1&value=Врач-терапевт&version=1.0
    """
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'code',
                openapi.IN_QUERY,
                description="Код элемента справочника",
                type=openapi.TYPE_STRING,
                required=True
            ),
            openapi.Parameter(
                'value',
                openapi.IN_QUERY,
                description="Значение элемента справочника",
                type=openapi.TYPE_STRING,
                required=True
            ),
            openapi.Parameter(
                'version',
                openapi.IN_QUERY,
                description="Версия справочника (необязательно)",
                type=openapi.TYPE_STRING,
                required=False
            )
        ],
        responses={
            200: openapi.Response(
                description="Результат валидации",
                examples={
                    "application/json": {
                        "valid": True,
                        "message": "Element exists in the specified version"
                    }
                }
            ),
            400: "Отсутствуют обязательные параметры",
            404: "Справочник не найден"
        },
        operation_description="Валидация элемента справочника. "
                              "Проверяет, присутствует ли элемент с указанными кодом и значением "
                              "в указанной версии справочника. Если версия не указана, "
                              "проверка выполняется по текущей версии."
    )
    def get(self, request, id: int) -> Response:
        """
        Handle GET request to validate an element.
        """
        code = request.query_params.get('code')
        value = request.query_params.get('value')
        
        if not code or not value:
            return Response(
                {"error": "Both 'code' and 'value' parameters are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            refbook = Refbook.objects.get(id=id)
        except Refbook.DoesNotExist:
            return Response(
                {"error": "Refbook not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        version_param = request.query_params.get('version')
        
        if version_param:
            try:
                version = RefbookVersion.objects.get(
                    refbook=refbook,
                    version=version_param
                )
            except RefbookVersion.DoesNotExist:
                return Response(
                    {
                        "valid": False,
                        "message": f"Version '{version_param}' not found for this refbook"
                    },
                    status=status.HTTP_200_OK
                )
        else:
            version = refbook.get_current_version()
            if not version:
                return Response(
                    {
                        "valid": False,
                        "message": "No active version found for this refbook"
                    },
                    status=status.HTTP_200_OK
                )
        
        element_exists = RefbookElement.objects.filter(
            version=version,
            code=code,
            value=value
        ).exists()
        
        if element_exists:
            return Response({
                "valid": True,
                "message": "Element exists in the specified version"
            })
        else:
            return Response({
                "valid": False,
                "message": f"Element with code '{code}' and value '{value}' not found in version {version.version}"
            })
