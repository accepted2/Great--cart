"""Isolated portfolio catalogue. No personal data, no live payments."""
from pathlib import Path
import os

ASSETS = {name:"media/photos/categories/"+name for name in (
    "ATX-Jeans.jpg","Blue-Shirt.jpg","Great-Tshirt.jpg","Mavi_jeans.jpg",
    "Puma-Ferrari-Shoes.jpg","US-Polo-Assn_Jacket.jpg","Wrangler-Shirt.jpg",
    "jordan-true-flight-basketball-shoes.jpg","jackets.jpg","jeans.jpg","shirts.jpg","shoes.png","tshirts.jpg")}
CATEGORIES = (
    ("demo-shirts","Shirts","shirts.jpg"),
    ("demo-denim","Denim","jeans.jpg"),
    ("demo-tshirts","T-shirts","tshirts.jpg"),
    ("demo-jackets","Jackets","jackets.jpg"),
    ("demo-shoes","Footwear","shoes.png"),
)
PRODUCTS = (
    ("demo-blue-shirt","Blue Oxford Shirt","demo-shirts","Blue-Shirt.jpg",39,"Blue",("S","M","L","XL"),"A clean blue shirt for an everyday wardrobe. Pair with jeans or tailored trousers."),
    ("demo-wrangler-shirt","Wrangler Casual Shirt","demo-shirts","Wrangler-Shirt.jpg",45,"Blue",("S","M","L","XL"),"An easy casual layer with a classic shirt silhouette."),
    ("demo-atx-jeans","ATX Straight Jeans","demo-denim","ATX-Jeans.jpg",59,"Indigo",("30","32","34","36"),"Straight-cut denim with a timeless silhouette and everyday versatility."),
    ("demo-mavi-jeans","Mavi Denim Jeans","demo-denim","Mavi_jeans.jpg",69,"Blue",("30","32","34","36"),"Classic denim for relaxed and smart-casual outfits."),
    ("demo-tee","Great Everyday T-shirt","demo-tshirts","Great-Tshirt.jpg",25,"As shown",("S","M","L","XL"),"A simple T-shirt designed to anchor an everyday outfit."),
    ("demo-polo-jacket","US Polo Assn Jacket","demo-jackets","US-Polo-Assn_Jacket.jpg",89,"As shown",("S","M","L","XL"),"A versatile outerwear piece for transitional weather."),
    ("demo-puma-shoes","Puma Ferrari Sneakers","demo-shoes","Puma-Ferrari-Shoes.jpg",89,"As shown",("40","41","42","43","44"),"Sport-inspired footwear with a distinctive design."),
    ("demo-jordan","Jordan True Flight","demo-shoes","jordan-true-flight-basketball-shoes.jpg",119,"As shown",("40","41","42","43","44"),"Basketball-inspired high-top footwear for the sneaker collection."),
)
def context(request):
    return {"portfolio_demo":True}
def seed():
    from django.conf import settings
    from django.db import transaction
    from category.models import Category
    from store.models import Product,Variation
    assert settings.PORTFOLIO_DEMO
    with transaction.atomic():
        cats={}
        for slug,name,image in CATEGORIES:
            cats[slug],_=Category.objects.get_or_create(slug=slug,defaults={"category_name":name,"cat_image":"demo/"+image,"description":"Explore the sample "+name.lower()+" collection."})
        for slug,name,category,image,price,color,sizes,description in PRODUCTS:
            p,_=Product.objects.get_or_create(slug=slug,defaults={"product_name":name,"category":cats[category],"description":description,"image":"demo/"+image,"price":price,"stock":30,"is_available":True})
            Variation.objects.get_or_create(product=p,variation_category="color",variation_value=color)
            for size in sizes:
                Variation.objects.get_or_create(product=p,variation_category="size",variation_value=size)
    print("GREATKART_DEMO_SEED_OK products=8 categories=5")
def bootstrap():
    import django
    from filelock import FileLock
    from django.core.management import call_command
    django.setup()
    from django.conf import settings
    with FileLock(str(settings.BASE_DIR / ".portfolio-demo.lock"), timeout=120):
        call_command("migrate", interactive=False, verbosity=0)
        seed()
        from django.test import Client
        from django.test.utils import override_settings
        from store.models import Product
        with override_settings(ALLOWED_HOSTS=["testserver"]):
            client=Client()
            assert Product.objects.filter(slug__startswith="demo-").count()==8
            assert client.get("/").status_code==200
            assert client.get("/store/",{"sort":"price-asc"}).status_code==200
            assert client.get(Product.objects.get(slug="demo-blue-shirt").get_url()).status_code==200
        print("GREATKART_DEMO_HTTP_OK")
