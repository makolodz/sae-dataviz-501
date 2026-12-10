from django.urls import path

from . import views

app_name = "soins"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("carte/", views.carte, name="carte"),
    path("inegalites/", views.gradient, name="gradient"),
    path("non-assures/", views.profil, name="profil"),
    path("methodologie/", views.methodologie, name="methodologie"),
    path("api/prevalence/", views.api_prevalence, name="api_prevalence"),
]
