from django.shortcuts import redirect


class AdminAreaGateMiddleware:
    """Keep the Django admin interface private to signed-in EcoCircuit admins."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/admin/"):
            user = request.user
            if not (user.is_authenticated and user.is_staff and user.role == "admin"):
                return redirect("home")
        return self.get_response(request)
