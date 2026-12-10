from django import forms

from brfss.variables import DIMENSIONS_BY_NAME, INDICATORS

KEY_INDICATORS = (
    "sans_couverture_18_64",
    "renoncement_cout",
    "sans_medecin_traitant",
    "sans_checkup_1an",
)
GRADIENT_DIMENSIONS = ("revenu", "diplome", "age", "origine", "milieu", "sexe")
PROFILE_DIMENSIONS = (
    "age",
    "revenu",
    "diplome",
    "emploi",
    "origine",
    "milieu",
    "sexe",
    "statut_marital",
    "logement",
)
DEFAULT_INDICATOR = "sans_couverture_18_64"


def _dimension_choices(names: tuple[str, ...]) -> list[tuple[str, str]]:
    return [(n, DIMENSIONS_BY_NAME[n].label) for n in names]


class IndicatorForm(forms.Form):
    indicateur = forms.ChoiceField(
        label="Indicateur",
        choices=[(i.name, i.label) for i in INDICATORS],
        initial=DEFAULT_INDICATOR,
    )


class GradientForm(forms.Form):
    par = forms.ChoiceField(
        label="Selon", choices=_dimension_choices(GRADIENT_DIMENSIONS), initial="revenu"
    )


class ProfileForm(forms.Form):
    par = forms.ChoiceField(
        label="Répartition par", choices=_dimension_choices(PROFILE_DIMENSIONS), initial="age"
    )


def cleaned_or_initial(form: forms.Form, field: str) -> str:
    """Valeur validée du champ, ou sa valeur initiale si le formulaire n'est pas soumis.

    Un formulaire soumis mais invalide lève `forms.ValidationError` (réponse 400).
    """
    if not form.is_bound or field not in form.data:
        return str(form.fields[field].initial)
    if not form.is_valid():
        raise forms.ValidationError(form.errors.as_text())
    return str(form.cleaned_data[field])
