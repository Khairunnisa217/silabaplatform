from django.urls import path
from . import views

urlpatterns = [
    # Admin URLs
    path('', views.login_admin, name='loginadmin'),
    path('loginadmin/', views.login_admin, name='loginadmin'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_admin, name='logout'),
    path('dashboard-admin/', views.dashboard, name='admin_dashboard'),
    
    # API untuk Staff Tasks
    path('api/staff-tasks/', views.staff_tasks_api, name='staff_tasks_api'),
    path('api/staff-tasks/<int:id>/', views.staff_task_detail_api, name='staff_task_detail_api'),
    
    # API untuk Data Assets
    path('api/data-assets/', views.data_assets_api, name='data_assets_api'),
    path('api/data-assets/<int:id>/', views.data_asset_detail_api, name='data_asset_detail_api'),
    
    # API untuk Archive Mapping
    path('api/archive-mapping/', views.archive_mapping_api, name='archive_mapping_api'),
    path('api/archive-mapping/<int:id>/', views.archive_mapping_detail_api, name='archive_mapping_detail_api'),
    
    # API untuk Survey Foto
    path('api/survey-foto/', views.survey_foto_api, name='survey_foto_api'),
    path('api/survey-foto/<int:id>/', views.survey_foto_detail_api, name='survey_foto_detail_api'),
    
    # NASABAH URLs (Lama)
    path('nasabah/dashboard/', views.nasabah_dashboard, name='nasabah_dashboard'),
    path('nasabah/ajukan-minat/', views.ajukan_minat, name='ajukan_minat'),
    
    # NASABAH REALTIME API (BARU)
    path('api/nasabah/assets/', views.nasabah_get_assets_api, name='nasabah_assets'),
    path('api/nasabah/asset/<int:asset_id>/', views.nasabah_get_asset_detail_api, name='nasabah_asset_detail'),
    path('api/nasabah/submit-minat/', views.nasabah_submit_minat_api, name='nasabah_submit_minat'),
    path('api/nasabah/minat-status/<str:email>/', views.nasabah_check_minat_status_api, name='nasabah_minat_status'),
    
    # Halaman nasabah realtime (BARU)
    path('nasabah/dashboard-realtime/', views.nasabah_dashboard, name='nasabah_dashboard_realtime'),
    
    # API untuk Missing Document
    path('api/missing-document/nasabah/', views.missing_document_nasabah_api, name='missing_document_nasabah'),
    path('api/missing-document/nasabah/create/', views.missing_document_nasabah_create_api, name='missing_document_nasabah_create'),
    path('api/missing-document/nasabah/delete/<str:id_nasabah>/', views.missing_document_nasabah_delete_api, name='missing_document_nasabah_delete'),
    path('api/missing-document/update-status/', views.missing_document_update_status_api, name='missing_document_update_status'),
    path('api/missing-document/update-pembayaran/', views.missing_document_update_pembayaran_api, name='missing_document_update_pembayaran'),
    path('api/missing-document/catatan/<str:id_nasabah>/<path:dokumen>/', views.missing_document_get_catatan_api, name='missing_document_catatan'),
    
    # API Asset Rekomendasi
    path('api/asset-rekomendasi/', views.asset_rekomendasi_api, name='asset_rekomendasi_api'),
    path('api/asset-rekomendasi/<int:id>/', views.asset_rekomendasi_detail_api, name='asset_rekomendasi_detail_api'),
    path('api/asset-show-to-nasabah/<int:asset_id>/', views.asset_show_to_nasabah, name='asset_show_to_nasabah'),
    path('api/asset-toggle-show/<int:asset_id>/', views.asset_toggle_show_to_nasabah, name='asset_toggle_show'),
    path('api/asset-shown-to-nasabah/', views.asset_get_shown_to_nasabah, name='asset_shown_to_nasabah'),
    path('api/force-update-assets/', views.force_update_all_assets, name='force_update'),
    path('api/data-assets/<int:asset_id>/publish/', views.publish_asset, name='publish_asset'),
    path('api/data-assets/<int:asset_id>/hide/', views.hide_asset, name='hide_asset'),

    # Tambahkan di urlpatterns
    path('api/kredit-per-tahun/', views.kredit_per_tahun_api, name='kredit_per_tahun_api'),
    # Tambahkan di urlpatterns
    path('api/statistik-lelang/', views.statistik_lelang_api, name='statistik_lelang_api'),
]