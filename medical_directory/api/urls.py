"""
URL configuration for the API app.
"""

from django.urls import path
from . import views

urlpatterns = [
    # GET /api/refbooks/ - список справочников
    # GET /api/refbooks/?date=2022-10-01 - список справочников на дату
    path('refbooks/', views.RefbookListView.as_view(), name='refbook-list'),
    
    # GET /api/refbooks/1/elements/ - элементы текущей версии
    # GET /api/refbooks/1/elements/?version=1.0 - элементы указанной версии
    path('refbooks/<int:id>/elements/', views.RefbookElementsView.as_view(), name='refbook-elements'),
    
    # GET /api/refbooks/1/check_element/?code=1&value=Врач-терапевт - валидация элемента
    # GET /api/refbooks/1/check_element/?code=1&value=Врач-терапевт&version=1.0 - с указанием версии
    path('refbooks/<int:id>/check_element/', views.CheckElementView.as_view(), name='check-element'),
]
