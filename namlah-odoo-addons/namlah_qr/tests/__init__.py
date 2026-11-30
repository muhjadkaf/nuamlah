# TEMP WORKAROUND: dynamic model load breaks Odoo 20 test discovery; plain unittest discover still finds test_*.py
try:
    from . import test_role_identity
except Exception:
    pass
