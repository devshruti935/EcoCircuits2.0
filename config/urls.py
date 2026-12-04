from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from accounts.forms import EmailOrUsernameAuthenticationForm
from accounts.views import approve_collector, dashboard, edit_profile, home, staff_dashboard, signup, verify_email
from pickups.views import claim_request, create_request, customer_rewards, update_pickup_status

urlpatterns = [
    path("", home, name="home"),
    path("signup/", signup, name="signup"),
    path("verify-email/", verify_email, name="verify_email"),
    path("login/", auth_views.LoginView.as_view(
        template_name="login.html", authentication_form=EmailOrUsernameAuthenticationForm,
        redirect_authenticated_user=True, next_page="dashboard",
    ), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", dashboard, name="dashboard"),
    path("profile/", edit_profile, name="edit_profile"),
    path("requests/new/", create_request, name="create_request"),
    path("rewards/", customer_rewards, name="customer_rewards"),
    path("requests/<int:request_id>/claim/", claim_request, name="claim_request"),
    path("requests/<int:request_id>/status/<str:status>/", update_pickup_status, name="update_pickup_status"),
    path("staff/", staff_dashboard, name="staff_dashboard"),
    path("staff/collectors/<int:user_id>/approve/", approve_collector, name="approve_collector"),
    path("admin/", admin.site.urls),
]
