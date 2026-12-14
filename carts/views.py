from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, MultipleObjectsReturned
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404

from carts.models import Cart, CartItem
from store.models import Product, Variation


# Create your views here.
def _cart_id(request):
    cart = request.session.session_key
    if not cart:
        cart = request.session.create()
    return cart
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import Sum
from django.contrib import messages

def _owned_items(request):
    if request.user.is_authenticated:
        return CartItem.objects.filter(user=request.user,is_active=True)
    return CartItem.objects.filter(cart__cart_id=_cart_id(request),user__isnull=True,is_active=True)

@require_POST
@transaction.atomic
def add_cart(request, product_id):
    product=get_object_or_404(Product,is_available=True,pk=product_id)
    variants=[]
    for category in ("color","size"):
        options=Variation.objects.filter(product=product,variation_category=category,is_active=True)
        if options.exists():
            option=options.filter(variation_value__iexact=request.POST.get(category,"")).first()
            if option is None:
                messages.error(request,"Please select an available "+category+".")
                return redirect(product.get_url())
            variants.append(option)
    items=_owned_items(request).filter(product=product)
    if (items.aggregate(total=Sum("quantity"))["total"] or 0)>=product.stock:
        messages.error(request,"No more units are available.")
        return redirect("cart")
    desired={v.pk for v in variants}
    for item in items.prefetch_related("variations"):
        if {v.pk for v in item.variations.all()}==desired:
            item.quantity+=1
            item.save(update_fields=["quantity"])
            return redirect("cart")
    owner={"user":request.user} if request.user.is_authenticated else {"cart":Cart.objects.get_or_create(cart_id=_cart_id(request))[0]}
    item=CartItem.objects.create(product=product,quantity=1,**owner)
    item.variations.set(variants)
    return redirect("cart")

@require_POST
def remove_cart(request,product_id,cart_item_id):
    item=get_object_or_404(_owned_items(request),pk=cart_item_id,product_id=product_id)
    if item.quantity>1:
        item.quantity-=1
        item.save(update_fields=["quantity"])
    else:
        item.delete()
    return redirect("cart")

@require_POST
def remove_cart_item(request,product_id,cart_item_id):
    get_object_or_404(_owned_items(request),pk=cart_item_id,product_id=product_id).delete()
    return redirect("cart")

def cart(request, total =0, quantity=0, cart_items =None):
    try:
        tax =0
        grand_total =0
        if request.user.is_authenticated:
            cart_items = CartItem.objects.filter(user=request.user, is_active=True)
        else:
            cart = Cart.objects.get(cart_id = _cart_id(request))
            cart_items = CartItem.objects.filter(cart=cart,is_active=True)
        for cart_item in cart_items:
            total +=(cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity
        tax = (2 * total)/100
        grand_total = total + tax
    except ObjectDoesNotExist:
        pass

    context = {
        'total': total,
        'quantity': quantity,
        'cart_items': cart_items,
        'tax': tax,
        'grand_total': grand_total,
    }
    return render(request, 'store/cart.html',context)

@login_required(login_url='login')
def checkout(request, total =0, quantity=0, cart_items =None):
    try:
        tax = 0
        grand_total = 0
        if request.user.is_authenticated:
            cart_items = CartItem.objects.filter(user=request.user, is_active=True)
        else:
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_items = CartItem.objects.filter(cart=cart, is_active=True)
        for cart_item in cart_items:
            total += (cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity
        tax = (2 * total) / 100
        grand_total = total + tax
    except ObjectDoesNotExist:
        pass

    context = {
        'total': total,
        'quantity': quantity,
        'cart_items': cart_items,
        'tax': tax,
        'grand_total': grand_total,
    }
    return render(request,'store/checkout.html',context)

