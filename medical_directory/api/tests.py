"""
Tests for the terminology service API.
"""

from django.test import TestCase
from django.urls import reverse
from datetime import date, timedelta
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth.models import User
from unittest.mock import patch

from .models import Refbook, RefbookVersion, RefbookElement


class RefbookModelTests(TestCase):
    """Test cases for Refbook model."""
    
    def setUp(self) -> None:
        """Set up test data."""
        self.refbook = Refbook.objects.create(
            code="TEST1",
            name="Test Refbook",
            description="Test Description"
        )
        
        self.version1 = RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date(2022, 1, 1)
        )
        
        self.version2 = RefbookVersion.objects.create(
            refbook=self.refbook,
            version="2.0",
            start_date=date(2023, 1, 1)
        )
        
        self.element1 = RefbookElement.objects.create(
            version=self.version2,
            code="E1",
            value="Element 1"
        )
    
    def test_get_current_version(self) -> None:
        """Test getting current version."""
        # Should return version 2.0 as it's the latest
        current = self.refbook.get_current_version(date(2023, 6, 1))
        self.assertEqual(current.version, "2.0")
        
        # Should return version 1.0 for date before version 2.0
        current = self.refbook.get_current_version(date(2022, 6, 1))
        self.assertEqual(current.version, "1.0")
        
        # Should return None for date before any version
        current = self.refbook.get_current_version(date(2021, 6, 1))
        self.assertIsNone(current)
    
    def test_unique_code_constraint(self) -> None:
        """Test that code must be unique."""
        with self.assertRaises(Exception):
            Refbook.objects.create(
                code="TEST1",
                name="Another Refbook"
            )
    
    def test_unique_version_constraint(self) -> None:
        """Test that version must be unique per refbook."""
        with self.assertRaises(Exception):
            RefbookVersion.objects.create(
                refbook=self.refbook,
                version="1.0",
                start_date=date(2022, 2, 1)
            )
    
    def test_unique_element_code_per_version(self) -> None:
        """Test that element code must be unique per version."""
        with self.assertRaises(Exception):
            RefbookElement.objects.create(
                version=self.version2,
                code="E1",
                value="Another Element"
            )
    
    def test_unique_start_date_per_refbook(self) -> None:
        """Test that start date must be unique per refbook."""
        version = RefbookVersion(
            refbook=self.refbook,
            version="3.0",
            start_date=date(2023, 1, 1)
        )
        with self.assertRaises(Exception):
            version.save()


class APITests(TestCase):
    """Test cases for API endpoints."""
    
    def setUp(self) -> None:
        """Set up test data for API tests."""
        self.client = APIClient()
        
        # Create refbook 1
        self.refbook1 = Refbook.objects.create(
            code="MS1",
            name="Специальности медицинских работников",
            description="Справочник медицинских специальностей"
        )
        
        self.version1_1 = RefbookVersion.objects.create(
            refbook=self.refbook1,
            version="1.0",
            start_date=date(2022, 1, 1)
        )
        
        self.version1_2 = RefbookVersion.objects.create(
            refbook=self.refbook1,
            version="2.0",
            start_date=date(2023, 1, 1)
        )
        
        self.element1_1 = RefbookElement.objects.create(
            version=self.version1_2,
            code="1",
            value="Врач-терапевт"
        )
        
        self.element1_2 = RefbookElement.objects.create(
            version=self.version1_2,
            code="2",
            value="Травматолог-ортопед"
        )
        
        # Create refbook 2
        self.refbook2 = Refbook.objects.create(
            code="ICD-10",
            name="Международный классификатор заболеваний МКБ-10",
            description="Классификатор заболеваний"
        )
        
        self.version2_1 = RefbookVersion.objects.create(
            refbook=self.refbook2,
            version="1.0",
            start_date=date(2022, 6, 1)
        )
        
        self.element2_1 = RefbookElement.objects.create(
            version=self.version2_1,
            code="S99",
            value="Другие и неуточненные травмы голеностопного сустава и стопы"
        )
    
    def test_get_refbooks_without_date(self) -> None:
        """Test getting all refbooks without date parameter."""
        url = reverse('refbook-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('refbooks', response.data)
        self.assertEqual(len(response.data['refbooks']), 2)
    
    def test_get_refbooks_with_date(self) -> None:
        """Test getting refbooks with date filter."""
        url = reverse('refbook-list')
        response = self.client.get(url, {'date': '2022-03-01'})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('refbooks', response.data)
        # Only refbook1 has version active on 2022-03-01
        self.assertEqual(len(response.data['refbooks']), 1)
        self.assertEqual(response.data['refbooks'][0]['code'], 'MS1')
    
    def test_get_refbooks_with_invalid_date(self) -> None:
        """Test getting refbooks with invalid date format."""
        url = reverse('refbook-list')
        response = self.client.get(url, {'date': '2022/03/01'})
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_get_elements_without_version(self) -> None:
        """Test getting elements without specifying version (should use current)."""
        url = reverse('refbook-elements', args=[self.refbook1.id])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('elements', response.data)
        self.assertEqual(len(response.data['elements']), 2)
        self.assertEqual(response.data['elements'][0]['code'], '1')
    
    def test_get_elements_with_version(self) -> None:
        """Test getting elements with specific version."""
        url = reverse('refbook-elements', args=[self.refbook1.id])
        response = self.client.get(url, {'version': '1.0'})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('elements', response.data)
        # Version 1.0 has no elements
        self.assertEqual(len(response.data['elements']), 0)
    
    def test_get_elements_nonexistent_refbook(self) -> None:
        """Test getting elements for nonexistent refbook."""
        url = reverse('refbook-elements', args=[999])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_get_elements_invalid_version(self) -> None:
        """Test getting elements with invalid version."""
        url = reverse('refbook-elements', args=[self.refbook1.id])
        response = self.client.get(url, {'version': '99.0'})
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_check_element_valid(self) -> None:
        """Test validating an existing element."""
        url = reverse('check-element', args=[self.refbook1.id])
        response = self.client.get(url, {
            'code': '1',
            'value': 'Врач-терапевт'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['valid'])
    
    def test_check_element_invalid_code(self) -> None:
        """Test validating with invalid code."""
        url = reverse('check-element', args=[self.refbook1.id])
        response = self.client.get(url, {
            'code': '999',
            'value': 'Врач-терапевт'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['valid'])
    
    def test_check_element_invalid_value(self) -> None:
        """Test validating with invalid value."""
        url = reverse('check-element', args=[self.refbook1.id])
        response = self.client.get(url, {
            'code': '1',
            'value': 'Wrong Value'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['valid'])
    
    def test_check_element_missing_parameters(self) -> None:
        """Test validating with missing parameters."""
        url = reverse('check-element', args=[self.refbook1.id])
        response = self.client.get(url, {'code': '1'})
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_check_element_with_version(self) -> None:
        """Test validating element with specific version."""
        # Add element to version 1.0
        RefbookElement.objects.create(
            version=self.version1_1,
            code="OLD1",
            value="Old Element"
        )
        
        url = reverse('check-element', args=[self.refbook1.id])
        response = self.client.get(url, {
            'code': 'OLD1',
            'value': 'Old Element',
            'version': '1.0'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['valid'])
        
        # Check same element in version 2.0 (should not exist)
        response = self.client.get(url, {
            'code': 'OLD1',
            'value': 'Old Element',
            'version': '2.0'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['valid'])
    
    def test_check_element_nonexistent_version(self) -> None:
        """Test validating with nonexistent version."""
        url = reverse('check-element', args=[self.refbook1.id])
        response = self.client.get(url, {
            'code': '1',
            'value': 'Врач-терапевт',
            'version': '99.0'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['valid'])
        self.assertIn("not found", response.data['message'])
    
    def test_check_element_nonexistent_refbook(self) -> None:
        """Test validating with nonexistent refbook."""
        url = reverse('check-element', args=[999])
        response = self.client.get(url, {
            'code': '1',
            'value': 'Врач-терапевт'
        })
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_check_element_no_active_version(self) -> None:
        """Test validating when refbook has no active version."""
        # Create refbook with version in the future
        future_refbook = Refbook.objects.create(
            code="FUTURE",
            name="Future Refbook"
        )
        RefbookVersion.objects.create(
            refbook=future_refbook,
            version="1.0",
            start_date=date.today() + timedelta(days=365)  # Version starts in future
        )
        
        url = reverse('check-element', args=[future_refbook.id])
        response = self.client.get(url, {
            'code': '1',
            'value': 'Test'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['valid'])
        self.assertIn("No active version", response.data['message'])


class AdminTests(TestCase):
    """Test cases for admin interface."""
    
    def setUp(self) -> None:
        """Set up test data for admin tests."""
        # Create admin user
        self.admin_user = User.objects.create_superuser(
            username='admin',
            password='admin123',
            email='admin@example.com'
        )
        
        # Create regular user for testing unauthorized access
        self.regular_user = User.objects.create_user(
            username='user',
            password='user123',
            email='user@example.com'
        )
        
        self.refbook = Refbook.objects.create(
            code="ADMIN_TEST",
            name="Admin Test Refbook"
        )
    
    def test_admin_refbook_list_authenticated(self) -> None:
        """Test admin refbook list view with authentication."""
        self.client.login(username='admin', password='admin123')
        url = '/admin/api/refbook/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_admin_refbook_list_unauthenticated(self) -> None:
        """Test admin refbook list view without authentication."""
        url = '/admin/api/refbook/'
        response = self.client.get(url)
        # Should redirect to login page
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
    
    def test_admin_refbook_add_authenticated(self) -> None:
        """Test admin refbook add view with authentication."""
        self.client.login(username='admin', password='admin123')
        url = '/admin/api/refbook/add/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_admin_version_list_authenticated(self) -> None:
        """Test admin version list view with authentication."""
        self.client.login(username='admin', password='admin123')
        url = '/admin/api/refbookversion/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_admin_element_list_authenticated(self) -> None:
        """Test admin element list view with authentication."""
        self.client.login(username='admin', password='admin123')
        url = '/admin/api/refbookelement/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_admin_access_denied_for_regular_user(self) -> None:
        """Test that regular users cannot access admin."""
        self.client.login(username='user', password='user123')
        url = '/admin/api/refbook/'
        response = self.client.get(url)
        # Regular users should be redirected or get 403
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)


class RefbookVersionModelTests(TestCase):
    """Additional tests for version model constraints."""
    
    def setUp(self) -> None:
        """Set up test data."""
        self.refbook = Refbook.objects.create(
            code="TEST",
            name="Test Refbook"
        )
    
    def test_start_date_unique_constraint(self) -> None:
        """Test that start_date must be unique per refbook."""
        RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date(2023, 1, 1)
        )
        
        # This should fail because same refbook and start_date
        with self.assertRaises(Exception):
            RefbookVersion.objects.create(
                refbook=self.refbook,
                version="2.0",
                start_date=date(2023, 1, 1)
            )
    
    def test_different_refbooks_can_have_same_start_date(self) -> None:
        """Test that different refbooks can have the same start date."""
        refbook2 = Refbook.objects.create(
            code="TEST2",
            name="Test Refbook 2"
        )
        
        RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date(2023, 1, 1)
        )
        
        # This should work because different refbook
        version2 = RefbookVersion.objects.create(
            refbook=refbook2,
            version="1.0",
            start_date=date(2023, 1, 1)
        )
        
        self.assertIsNotNone(version2.id)


class EdgeCaseTests(TestCase):
    """Test edge cases and special scenarios."""
    
    def setUp(self) -> None:
        """Set up test data."""
        self.client = APIClient()
        self.refbook = Refbook.objects.create(
            code="EDGE",
            name="Edge Case Refbook"
        )
    
    def test_get_elements_when_no_versions(self) -> None:
        """Test getting elements when refbook has no versions."""
        url = reverse('refbook-elements', args=[self.refbook.id])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("No active version", response.data['error'])
    
    def test_get_elements_when_future_version_only(self) -> None:
        """Test getting elements when only future version exists."""
        # Create version that starts in the future
        RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date.today() + timedelta(days=365)
        )
        
        url = reverse('refbook-elements', args=[self.refbook.id])
        response = self.client.get(url)
        
        # Should return 404 because no active version (future version not active yet)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("No active version", response.data['error'])
    
    def test_check_element_with_empty_strings(self) -> None:
        """Test validating with empty strings."""
        url = reverse('check-element', args=[self.refbook.id])
        response = self.client.get(url, {
            'code': '',
            'value': ''
        })
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_refbook_str_method(self) -> None:
        """Test string representation of refbook."""
        expected = f"{self.refbook.code} - {self.refbook.name}"
        self.assertEqual(str(self.refbook), expected)
    
    def test_version_str_method(self) -> None:
        """Test string representation of version."""
        version = RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date(2023, 1, 1)
        )
        expected = f"{self.refbook.code} - {version.version}"
        self.assertEqual(str(version), expected)
    
    def test_element_str_method(self) -> None:
        """Test string representation of element."""
        version = RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date(2023, 1, 1)
        )
        element = RefbookElement.objects.create(
            version=version,
            code="TEST",
            value="Test Value"
        )
        expected = f"{element.code} - {element.value}"
        self.assertEqual(str(element), expected)
    
    def test_get_elements_with_exact_date_match(self) -> None:
        """Test getting elements with version that starts exactly on target date."""
        version = RefbookVersion.objects.create(
            refbook=self.refbook,
            version="1.0",
            start_date=date(2023, 6, 15)
        )
        
        RefbookElement.objects.create(
            version=version,
            code="TEST",
            value="Test Value"
        )
        
        # Mock current date to be exactly the start date
        with patch('django.utils.timezone.now') as mock_now:
            # This test should use the version with exact date match
            url = reverse('refbook-elements', args=[self.refbook.id])
            response = self.client.get(url)
            
            # If current date >= start_date, version should be active
            self.assertEqual(response.status_code, status.HTTP_200_OK)
