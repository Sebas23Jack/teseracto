
from django import template
from empresa.models import Localidad

register = template.Library()

@register.filter
def add_data_padre(field):
    """
    Agrega el atributo data-padre a cada option del campo ciudad.
    """
    if not hasattr(field, 'field'):
        return field
    # Construir el select manualmente
    html = f'<select name="{field.name}" id="{field.id_for_label}" class="form-control">'
    for obj in field.field.queryset:
        selected = 'selected' if str(obj.id) == str(field.value()) else ''
        padre_id = obj.padre.id if obj.padre else ''
        html += f'<option value="{obj.id}" data-padre="{padre_id}" {selected}>{obj.nombre}</option>'
    html += '</select>'
    return html