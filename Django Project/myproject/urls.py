from django.contrib import admin
from django.urls import include, path
from supply_chain import views

urlpatterns = [
    path('', views.homepage, name='homepage'),
    path('supply_chain/', include('supply_chain.urls')),
    path('admin/', admin.site.urls),
]