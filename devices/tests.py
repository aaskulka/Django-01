from io import StringIO
from ipaddress import ip_address, ip_network

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.template.defaultfilters import date
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceTests(TestCase):
	def setUp(self):
		self.device = Device.objects.create(
			device_id='R001',
			device_name='Core router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.0.2.1',
			location='Server room',
		)

	def test_defaults_and_string(self):
		self.assertEqual(self.device.status, Device.Status.ONLINE)
		self.assertIsNotNone(self.device.created_at)
		self.assertEqual(str(self.device), 'R001 - Core router')

	def test_validation(self):
		duplicate = Device(
			device_id='R001', device_name='Other', device_type='Invalid',
			ip_address='not-an-ip', status='Invalid', location='Office',
		)
		with self.assertRaises(ValidationError) as error:
			duplicate.full_clean()
		self.assertEqual(set(error.exception.message_dict), {'device_id', 'device_type', 'ip_address', 'status'})

	def test_device_id_is_unique_in_database(self):
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(
				device_id='R001',
				device_name='Duplicate router',
				device_type=Device.DeviceType.ROUTER,
				ip_address='192.0.2.2',
				location='Office',
			)

	def test_device_is_registered_with_admin(self):
		self.assertTrue(admin.site.is_registered(Device))
		self.assertIsInstance(admin.site.get_model_admin(Device), DeviceAdmin)

	def test_admin_configuration_and_search(self):
		device_admin = admin.site._registry[Device]
		self.assertEqual(device_admin.list_display, ('device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location'))
		self.assertEqual(device_admin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(device_admin.list_filter, ('device_type', 'status'))
		self.assertEqual(device_admin.ordering, ('device_id',))
		user = get_user_model().objects.create_superuser(username='admin-test')
		self.client.force_login(user)
		for search in ('R001', 'Core router', '192.0.2.1'):
			response = self.client.get(reverse('admin:devices_device_changelist'), {'q': search})
			self.assertContains(response, 'Core router')


class FrontendTests(TestCase):
	def setUp(self):
		self.router = Device.objects.create(
			device_id='R001', device_name='Core router', device_type=Device.DeviceType.ROUTER,
			ip_address='192.0.2.1', location='North office',
		)
		self.switch = Device.objects.create(
			device_id='S001', device_name='Edge switch', device_type=Device.DeviceType.SWITCH,
			ip_address='192.0.2.2', status=Device.Status.OFFLINE, location='North office',
		)
		Device.objects.create(
			device_id='V001', device_name='App server', device_type=Device.DeviceType.SERVER,
			ip_address='2001:db8::1', location='South office',
		)

	def test_dashboard_counts(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['counts'], {'total': 3, 'online': 2, 'offline': 1, 'locations': 2})
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_inventory_displays_device_fields(self):
		response = self.client.get(reverse('devices:device_list'))
		for value in ('R001', 'Core router', 'Router', '192.0.2.1', 'Online', 'North office', date(self.router.created_at, 'M j, Y')):
			self.assertContains(response, value)
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_by_name_id_ip_and_location(self):
		for query in ('core ROUTER', 'r001', '192.0.2.1'):
			response = self.client.get(reverse('devices:device_list'), {'q': query})
			self.assertContains(response, 'Core router')
			self.assertNotContains(response, 'Edge switch')
		response = self.client.get(reverse('devices:device_list'), {'q': 'south'})
		self.assertContains(response, 'App server')
		self.assertNotContains(response, 'Core router')

	def test_combined_filters_preserve_inputs(self):
		response = self.client.get(reverse('devices:device_list'), {'q': 'office', 'device_type': 'Switch', 'status': 'Offline'})
		self.assertContains(response, 'Edge switch')
		self.assertNotContains(response, 'Core router')
		self.assertContains(response, 'value="office"')
		self.assertContains(response, 'value="Switch" selected')
		self.assertContains(response, 'value="Offline" selected')
		self.assertEqual(Device.objects.count(), 3)

	def test_individual_filters(self):
		for filters in ({'device_type': 'Switch'}, {'status': 'Offline'}):
			response = self.client.get(reverse('devices:device_list'), filters)
			self.assertContains(response, 'Edge switch')
			self.assertNotContains(response, 'Core router')
			self.assertContains(response, 'href="{}">Clear'.format(reverse('devices:device_list')))

	def test_empty_state_and_escaped_search(self):
		response = self.client.get(reverse('devices:device_list'), {'q': '<script>'})
		self.assertContains(response, 'No devices found')
		self.assertContains(response, '&lt;script&gt;')
		self.assertNotContains(response, '<script>')
		Device.objects.all().delete()
		self.assertContains(self.client.get(reverse('devices:device_list')), 'No devices found')
		self.assertEqual(self.client.get(reverse('devices:dashboard')).context['counts'], {'total': 0, 'online': 0, 'offline': 0, 'locations': 0})


class SeedDevicesTests(TestCase):
	def seed(self):
		output = StringIO()
		call_command('seed_devices', stdout=output)
		return output.getvalue()

	def test_seed_counts_and_idempotency(self):
		self.assertIn('Created: 15; existing: 0; current total: 15', self.seed())
		self.assertIn('Created: 0; existing: 15; current total: 15', self.seed())
		self.assertEqual(Device.objects.count(), 15)
		for device_type in Device.DeviceType.values:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(set(Device.objects.values_list('location', flat=True)), {'Chennai', 'Bengaluru', 'Hyderabad', 'Coimbatore', 'Mumbai'})
		for device in Device.objects.all():
			device.full_clean()
			self.assertIn(ip_address(device.ip_address), ip_network('10.0.0.0/8'))

	def test_existing_records_are_not_overwritten(self):
		existing = Device.objects.create(
			device_id='NP-R001', device_name='Learner router', device_type=Device.DeviceType.SERVER,
			ip_address='192.168.10.10', status=Device.Status.OFFLINE, location='Learner site',
		)
		Device.objects.create(
			device_id='LEARNER-1', device_name='Learner switch', device_type=Device.DeviceType.SWITCH,
			ip_address='192.168.10.11', location='Learner site',
		)
		created_at = existing.created_at
		self.assertIn('Created: 14; existing: 1; current total: 16', self.seed())
		existing.refresh_from_db()
		self.assertEqual((existing.device_name, existing.device_type, existing.ip_address, existing.status, existing.location, existing.created_at),
			('Learner router', Device.DeviceType.SERVER, '192.168.10.10', Device.Status.OFFLINE, 'Learner site', created_at))
		self.assertTrue(Device.objects.filter(device_id='LEARNER-1', device_name='Learner switch').exists())

	def test_seeded_dashboard_inventory_and_admin_filters(self):
		self.seed()
		dashboard = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(dashboard.context['counts'], {'total': 15, 'online': 11, 'offline': 4, 'locations': 5})
		self.assertContains(dashboard, reverse('admin:devices_device_add'))
		inventory = self.client.get(reverse('devices:device_list'), {'q': 'Hyderabad', 'device_type': 'Router', 'status': 'Offline'})
		self.assertQuerySetEqual(inventory.context['devices'], ['NP-R003'], transform=lambda device: device.device_id)
		self.assertContains(inventory, reverse('admin:devices_device_add'))
		user = get_user_model().objects.create_superuser(username='seed-admin-test')
		self.client.force_login(user)
		admin_list = reverse('admin:devices_device_changelist')
		for search in ('NP-R003', 'WAN Router', '10.30.1.1'):
			self.assertContains(self.client.get(admin_list, {'q': search}), 'Hyderabad WAN Router')
		filtered = self.client.get(admin_list, {'device_type__exact': 'Router', 'status__exact': 'Offline'})
		self.assertContains(filtered, 'Hyderabad WAN Router')
		self.assertNotContains(filtered, 'Mumbai Core Router')
		self.assertNotContains(filtered, 'Bengaluru Distribution Switch')
