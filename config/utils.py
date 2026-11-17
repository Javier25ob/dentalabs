from django.core.paginator import Paginator


def paginar(request, consulta, por_pagina=12):
    """
    Divide una lista en páginas. Devuelve la página actual y el texto de los
    filtros (para que los botones de página no pierdan la búsqueda).
    """
    pagina = Paginator(consulta, por_pagina).get_page(request.GET.get("page"))
    filtros = request.GET.copy()
    filtros.pop("page", None)
    return pagina, filtros.urlencode()
