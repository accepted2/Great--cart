from django.shortcuts import render
from store.models import Product
from category.models import Category

def home(request):
    products = Product.objects.filter(is_available=True).select_related("category").order_by("-id")[:8]
    categories = Category.objects.all().order_by("category_name")
    return render(request,"home.html",{"products":products,"categories":categories})

def demo_image(request, filename):
    from django.conf import settings
    from django.http import FileResponse, Http404
    from .portfolio_demo import ASSETS
    if not getattr(settings,"PORTFOLIO_DEMO",False) or filename not in ASSETS:
        raise Http404
    return FileResponse((settings.BASE_DIR / ASSETS[filename]).open("rb"),content_type="image/jpeg" if filename.endswith(".jpg") else "image/png")
