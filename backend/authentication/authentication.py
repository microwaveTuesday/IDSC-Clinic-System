from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed


class ClinicSessionAuthentication(SessionAuthentication):
    """
    Django session authentication for the Clinic API.

    Returning an authenticate header allows DRF to distinguish an
    unauthenticated request (401) from an authenticated request that lacks
    permission (403).
    """

    def authenticate_header(self, request):
        return "Session"

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None and not result[0].is_superuser:
            raise AuthenticationFailed("Owner sign-in is required.")
        return result
