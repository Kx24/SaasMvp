"""DASH-10: Permissions-Policy sin features que Chrome ya no reconoce."""
from django.test import SimpleTestCase

from config.settings.security_headers import PERMISSIONS_POLICY


class PermissionsPolicyTests(SimpleTestCase):
    def test_sin_ambient_light_sensor(self):
        self.assertNotIn('ambient-light-sensor', PERMISSIONS_POLICY)

    def test_conserva_el_resto(self):
        for feature in ('accelerometer', 'camera', 'display-capture', 'encrypted-media',
                        'geolocation', 'gyroscope', 'magnetometer', 'microphone', 'usb'):
            self.assertEqual(PERMISSIONS_POLICY[feature], [], feature)
