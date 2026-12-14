from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect

from carts.models import CartItem
from carts.views import _cart_id
from category.models import Category
from orders.models import OrderProduct
from store.forms import ReviewForm
from store.models import Product, ReviewRating
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator

# Create your views here.
def catalogue(request, category=None):
    from store.models import Variation
    products = Product.objects.filter(is_available=True).select_related("category")
    if category:
        products = products.filter(category=category)
    keyword = request.GET.get("keyword","").strip()
    if keyword:
        products = products.filter(Q(description__icontains=keyword)|Q(product_name__icontains=keyword))
    size = request.GET.get("size","").strip()
    if size:
        products = products.filter(variation__variation_category="size",variation__variation_value__iexact=size,variation__is_active=True)
    for param, lookup in (("min_price","price__gte"),("max_price","price__lte")):
        try:
            value = int(request.GET.get(param,""))
            if value >= 0:
                products = products.filter(**{lookup:value})
        except (ValueError,TypeError):
            pass
    order = {"price-asc":"price","price-desc":"-price","newest":"-created_at"}.get(request.GET.get("sort"),"id")
    products=products.distinct().order_by(order,"id")
    count=products.count()
    sizes=list(Variation.objects.filter(variation_category="size",is_active=True).values_list("variation_value",flat=True).distinct().order_by("variation_value"))
    paged=Paginator(products,12).get_page(request.GET.get("page"))
    return render(request,"store/store.html",{"products":paged,"product_count":count,"category":category,"sizes":sizes})

def store(request, category_slug=None):
    category = get_object_or_404(Category,slug=category_slug) if category_slug else None
    return catalogue(request, category)

def product_detail(request,category_slug, product_slug):
    try:
        single_product = Product.objects.get(category__slug=category_slug, slug=product_slug)
        in_cart = CartItem.objects.filter(cart__cart_id=_cart_id(request),product=single_product).exists()

    except Exception as e:
        raise e

    if request.user.is_authenticated:

        try:
            orderproduct = OrderProduct.objects.filter(user=request.user, product_id = single_product.id).exists()
        except OrderProduct.DoesNotExist:
            orderproduct = None
    else:
        orderproduct = None

    reviews = ReviewRating.objects.filter(product_id=single_product.id, status=True)
    context = {
        'single_product': single_product,
        'in_cart': in_cart,
        'orderproduct':orderproduct,
        'reviews': reviews,
        'related': Product.objects.filter(category=single_product.category,is_available=True).exclude(pk=single_product.pk)[:4],
        'gallery': ['/media/demo/item-12-side.jpg','/media/demo/item-12-sole.jpg'] if single_product.slug == 'demo-high-top' else [],
    }
    return render(request,'store/product_detail.html', context)

def search(request):
    return catalogue(request)

def submit_review(request,product_id):
    url = request.META.get('HTTP_REFERER')
    if request.method == 'POST':
        try:
            reviews = ReviewRating.objects.get(user__id=request.user.id, product__id=product_id)
            form = ReviewForm(request.POST, instance=reviews)
            form.save()
            messages.success(request, 'Thank you! Your review has been updated')
            return redirect(url)
        except ReviewRating.DoesNotExist:
            form = ReviewForm(request.POST)
            if form.is_valid():
                data = ReviewRating()
                data.subject = form.cleaned_data['subject']
                data.rating = form.cleaned_data['rating']
                data.review = form.cleaned_data['review']
                data.ip = request.META.get('REMOTE_ADDR')
                data.product_id = product_id
                data.user_id = request.user.id
                data.save()
                messages.success(request, 'Thank you! Your review has been submitted')
                return redirect(url)
