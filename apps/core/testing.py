"""Utilidades compartidas por los tests."""
import cloudinary


class FakeCloudinaryMixin:
    """Fija un cloud_name: la CI no tiene credenciales y sin él no se arman URLs."""

    @classmethod
    def setUpClass(cls):
        previous = cloudinary.config().cloud_name
        cloudinary.config(cloud_name='test-cloud')
        cls.addClassCleanup(cloudinary.config, cloud_name=previous)
        super().setUpClass()
