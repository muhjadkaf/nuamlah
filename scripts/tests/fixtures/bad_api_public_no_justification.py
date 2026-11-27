from namlah_route import namlah_route


class SelftestPublicWithoutJustification:

    @namlah_route('/api/selftest/public', methods=['GET'], auth='public',
                  peran=['public'], scope=['public'])
    def public_without_reason(self):
        return {}
