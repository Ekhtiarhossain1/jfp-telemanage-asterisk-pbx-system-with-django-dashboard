"""
URL configuration for jfp_dashboard project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from pbx import views

admin.site.site_header = "JFP TeleManage"
admin.site.site_title = "JFP TeleManage"
admin.site.index_title = "Manage departments and extensions"

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('client/', views.client_dashboard, name='client_dashboard'),
    path('client/call-history/', views.client_call_history, name='client_call_history'),
    path('', views.dashboard, name='dashboard'),
    path('call-history/', views.call_history, name='call_history'),
    path('extensions/', views.extension_list, name='extension_list'),
    path('extensions/add/', views.extension_create, name='extension_create'),
    path('extensions/<int:pk>/', views.extension_detail, name='extension_detail'),
    path('extensions/<int:pk>/edit/', views.extension_edit, name='extension_edit'),
    path('extensions/<int:pk>/delete/', views.extension_delete, name='extension_delete'),
    path('departments/', views.department_list, name='department_list'),
    path('departments/add/', views.department_create, name='department_create'),
    path('departments/<int:pk>/', views.department_detail, name='department_detail'),
    path('departments/<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
    path('ivr-queues/', views.ivr_queue_list, name='ivr_queue_list'),
    path('ivr-queues/<int:pk>/edit/', views.ivr_queue_edit, name='ivr_queue_edit'),
    path('system-status/', views.system_status, name='system_status'),
    path('admin/', admin.site.urls),
]
