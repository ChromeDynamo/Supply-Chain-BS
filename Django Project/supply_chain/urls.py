from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('councils/', views.all_councils, name='councils'),
    path('councils/<slug:slug>/', views.council_detail, name='council_detail'),
    path('projects/', views.all_projects, name='projects'),
    path('projects/<int:project_id>/', views.project_detail, name='project_detail'),
    path('packages/', views.all_packages, name='packages'),
    path('packages/<int:package_id>/', views.package_detail, name='package_detail'),
    path('packages/<int:package_id>/submit-bid/', views.submit_bid, name='submit_bid'),
    path('packages/<int:package_id>/manage-bids/', views.manage_bids, name='manage_bids'),
    path('bids/<int:bid_id>/accept/', views.accept_bid, name='accept_bid'),
    path('bids/<int:bid_id>/reject/', views.reject_bid, name='reject_bid'),
    path('contractors/', views.all_contractors, name='contractors'),
    path('contractors/<slug:slug>/', views.contractor_detail, name='contractor_detail'),
    path('contracts/', views.all_contracts, name='contracts'),
    path('contracts/<int:contract_id>/', views.contract_detail, name='contract_detail'),
]