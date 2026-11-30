from django.contrib import admin
from .models import Category, EquipmentItem, UserQuizResult

admin.site.register(Category)
admin.site.register(EquipmentItem)
admin.site.register(UserQuizResult)