"""Isolated portfolio catalogue. No personal data, no live payments."""
from pathlib import Path
import os

ASSETS = {name:"media/photos/categories/"+name for name in (
    "ATX-Jeans.jpg","Blue-Shirt.jpg","Great-Tshirt.jpg","Mavi_jeans.jpg",
    "Puma-Ferrari-Shoes.jpg","US-Polo-Assn_Jacket.jpg","Wrangler-Shirt.jpg",
    "jordan-true-flight-basketball-shoes.jpg","jackets.jpg","jeans.jpg","shirts.jpg","shoes.png","tshirts.jpg")}
ASSETS.update({f'item-{n}.jpg':f'static/images/items/{n}.jpg' for n in range(1,13)})
ASSETS.update({'item-12-side.jpg':'static/images/items/12-1.jpg','item-12-sole.jpg':'static/images/items/12-2.jpg'})
CATEGORIES = (
    ("demo-shirts","Shirts","shirts.jpg"),
    ("demo-denim","Denim","jeans.jpg"),
    ("demo-tshirts","T-shirts","tshirts.jpg"),
    ("demo-jackets","Jackets","jackets.jpg"),
    ("demo-shoes","Footwear","shoes.png"),
    ("demo-accessories","Accessories","item-4.jpg"),
    ("demo-tech","Technology","item-7.jpg"),
    ("demo-home","Home","item-6.jpg"),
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
    ("demo-polo","Blue textured polo","demo-shirts","item-1.jpg",35,"Blue",("S","M","L","XL",),"Short-sleeve polo with a button placket and textured finish."),
    ("demo-parka","Camel hooded parka","demo-jackets","item-2.jpg",125,"Camel",("S","M","L","XL",),"Hooded outerwear with multiple front pockets and a warm-looking lining."),
    ("demo-shorts","Indigo denim shorts","demo-denim","item-3.jpg",42,"Indigo",("30","32","34","36",),"Classic five-pocket denim shorts for warmer days."),
    ("demo-backpack","Blue daypack","demo-accessories","item-4.jpg",65,"Blue",("One size",),"Compact zip-front backpack with top handles and a front pocket."),
    ("demo-sleeve","Cognac laptop sleeve","demo-accessories","item-5.jpg",49,"Cognac",("One size",),"Slim protective sleeve with a smooth cognac finish."),
    ("demo-chair","Charcoal lounge chair","demo-home","item-6.jpg",249,"Charcoal",("One size",),"A compact upholstered armchair with a curved back and dark legs."),
    ("demo-watch","Black smartwatch","demo-tech","item-7.jpg",199,"Black",("One size",),"Square-faced smartwatch with a black strap. Illustrative catalogue item."),
    ("demo-earbuds","White wireless earbuds","demo-tech","item-8.jpg",99,"White",("One size",),"Wireless earbuds with a compact charging case."),
    ("demo-headphones","Black over-ear headphones","demo-tech","item-9.jpg",149,"Black",("One size",),"Over-ear headphones with a padded headband and closed earcups."),
    ("demo-thermostat","Smart thermostat","demo-home","item-10.jpg",139,"Black",("One size",),"A wall-mounted smart thermostat with a digital display."),
    ("demo-camera","Compact action camera","demo-tech","item-11.jpg",229,"Black",("One size",),"Compact action camera with a wide-angle lens and front display."),
    ("demo-high-top","Navy leather high-top sneakers","demo-shoes","item-12.jpg",159,"Navy",("40","41","42","43","44",),"Navy high-top sneakers with contrasting white toe caps and soles."),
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
    print("GREATKART_DEMO_SEED_OK products=20 categories=8",flush=True)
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
            assert Product.objects.filter(slug__startswith="demo-").count()==20
            assert client.get("/").status_code==200
            assert client.get("/store/",{"sort":"price-asc"}).status_code==200
            product=Product.objects.get(slug="demo-blue-shirt")
            assert client.get(product.get_url()).status_code==200
            assert client.get("/accounts/login/").status_code==200
            assert client.get("/accounts/register/").status_code==200
            from django.db import transaction
            from accounts.models import Account
            from carts.models import CartItem
            from orders.models import Order
            from django.urls import reverse
            import uuid
            with transaction.atomic():
                try:
                    username="smoke-"+uuid.uuid4().hex[:12]
                    user=Account.objects.create_user(first_name="Test",last_name="Demo",username=username,email=username+"@example.invalid",password=None)
                    user.is_active=True;user.save(update_fields=["is_active"])
                    client.force_login(user)
                    assert client.post(reverse("add_cart",args=[product.pk]),{"color":"Blue","size":"M"}).status_code==302
                    item=CartItem.objects.get(user=user,product=product)
                    assert client.get(reverse("cart")).status_code==200
                    assert client.post(reverse("add_cart",args=[product.pk]),{"color":"Blue","size":"M"}).status_code==302
                    item.refresh_from_db();assert item.quantity==2
                    assert client.post(reverse("remove_cart",args=[product.pk,item.pk])).status_code==302
                    assert client.get(reverse("checkout")).status_code==200
                    address={"first_name":"Demo","last_name":"Test","email":"smoke@example.invalid","phone":"0000000000","address_line_1":"Demo street","address_line_2":"Unit 1","city":"Demo city","state":"Demo state","country":"Demo country","order_note":""}
                    assert client.post(reverse("place_order"),address).status_code==200
                    order=Order.objects.get(user=user)
                    result=client.post(reverse("demo_complete"),{"order_number":order.order_number},follow=True)
                    assert result.status_code==200 and b"Sample order complete" in result.content
                    assert not CartItem.objects.filter(user=user).exists()
                    assert client.get(reverse("dashboard")).status_code==200
                    print("GREATKART_ORDER_FLOW_OK",flush=True)
                finally:
                    transaction.set_rollback(True)
        print("GREATKART_DEMO_HTTP_OK",flush=True)
