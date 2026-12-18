from django.apps import AppConfig


def _xadmin_i18n_javascript(self, request):
    """Adapt Xadmin's old javascript_catalog call to Django 3.1's catalog view."""
    from django.views.i18n import JavaScriptCatalog

    return JavaScriptCatalog.as_view(
        packages=['django.contrib.admin', 'xadmin']
    )(request)


class ElectricConfig(AppConfig):
    name = 'electric'

    def ready(self):
        import xadmin.sites as xadmin_sites

        xadmin_sites.AdminSite.i18n_javascript = _xadmin_i18n_javascript
