from django.contrib import admin
from .models import RumahLelang, BiddingMinat, StaffTask, DataAsset, ArchiveMapping, SurveyFoto

# Model yang sudah ada
admin.site.register(RumahLelang)
admin.site.register(BiddingMinat)

# Model baru
admin.site.register(StaffTask)
admin.site.register(DataAsset)
admin.site.register(ArchiveMapping)
admin.site.register(SurveyFoto)