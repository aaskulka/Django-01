from django.core.management.base import BaseCommand

from devices.models import Device


DEVICES = (
	('NP-R001', 'Chennai Core Router', Device.DeviceType.ROUTER, '10.10.1.1', Device.Status.ONLINE, 'Chennai'),
	('NP-S001', 'Chennai Access Switch', Device.DeviceType.SWITCH, '10.10.1.2', Device.Status.ONLINE, 'Chennai'),
	('NP-V001', 'Chennai Application Server', Device.DeviceType.SERVER, '10.10.1.3', Device.Status.OFFLINE, 'Chennai'),
	('NP-R002', 'Bengaluru Edge Router', Device.DeviceType.ROUTER, '10.20.1.1', Device.Status.ONLINE, 'Bengaluru'),
	('NP-S002', 'Bengaluru Distribution Switch', Device.DeviceType.SWITCH, '10.20.1.2', Device.Status.OFFLINE, 'Bengaluru'),
	('NP-V002', 'Bengaluru Database Server', Device.DeviceType.SERVER, '10.20.1.3', Device.Status.ONLINE, 'Bengaluru'),
	('NP-R003', 'Hyderabad WAN Router', Device.DeviceType.ROUTER, '10.30.1.1', Device.Status.OFFLINE, 'Hyderabad'),
	('NP-S003', 'Hyderabad Access Switch', Device.DeviceType.SWITCH, '10.30.1.2', Device.Status.ONLINE, 'Hyderabad'),
	('NP-V003', 'Hyderabad Backup Server', Device.DeviceType.SERVER, '10.30.1.3', Device.Status.ONLINE, 'Hyderabad'),
	('NP-R004', 'Coimbatore Branch Router', Device.DeviceType.ROUTER, '10.40.1.1', Device.Status.ONLINE, 'Coimbatore'),
	('NP-S004', 'Coimbatore Access Switch', Device.DeviceType.SWITCH, '10.40.1.2', Device.Status.ONLINE, 'Coimbatore'),
	('NP-V004', 'Coimbatore File Server', Device.DeviceType.SERVER, '10.40.1.3', Device.Status.OFFLINE, 'Coimbatore'),
	('NP-R005', 'Mumbai Core Router', Device.DeviceType.ROUTER, '10.50.1.1', Device.Status.ONLINE, 'Mumbai'),
	('NP-S005', 'Mumbai Distribution Switch', Device.DeviceType.SWITCH, '10.50.1.2', Device.Status.ONLINE, 'Mumbai'),
	('NP-V005', 'Mumbai Monitoring Server', Device.DeviceType.SERVER, '10.50.1.3', Device.Status.ONLINE, 'Mumbai'),
)


class Command(BaseCommand):
	help = 'Create predefined devices without changing existing records.'

	def handle(self, *args, **options):
		created_count = 0
		for device_id, device_name, device_type, ip_address, status, location in DEVICES:
			_, created = Device.objects.get_or_create(
				device_id=device_id,
				defaults={
					'device_name': device_name,
					'device_type': device_type,
					'ip_address': ip_address,
					'status': status,
					'location': location,
				},
			)
			created_count += int(created)
		self.stdout.write(f'Created: {created_count}; existing: {len(DEVICES) - created_count}; current total: {Device.objects.count()}')