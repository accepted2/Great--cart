import datetime
import json

from django.core.mail import EmailMessage
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string

from carts.models import Cart, CartItem
from orders.forms import OrderForm
from orders.models import Order, Payment, OrderProduct
from store.models import Product


# Create your views here.
from django.contrib.auth.decorators import login_required

@login_required(login_url='login')
def place_order(request, total=0, quantity=0):
    current_user = request.user

    #if cart count is less than or equal to 0, then redirect to shop

    cart_items = CartItem.objects.filter(user=current_user)
    cart_count = cart_items.count()
    if cart_count <= 0:
        return redirect('store')

    grand_total = 0
    tax = 0
    for cart_item in cart_items:
        total += (cart_item.product.price * cart_item.quantity)
        quantity += cart_item.quantity
    tax = (2 * total) / 100
    grand_total = total + tax

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            #Store all the billing information inside Order table
            data = Order()
            data.user = current_user
            data.first_name = form.cleaned_data['first_name']
            data.last_name = form.cleaned_data['last_name']
            data.phone = form.cleaned_data['phone']
            data.email = form.cleaned_data['email']
            data.address_line_1 = form.cleaned_data['address_line_1']
            data.address_line_2 = form.cleaned_data['address_line_2']
            data.country = form.cleaned_data['country']
            data.state = form.cleaned_data['state']
            data.city = form.cleaned_data['city']
            data.order_note = form.cleaned_data['order_note']
            data.order_total = grand_total
            data.tax = tax
            data.ip = request.META.get('REMOTE_ADDR')
            data.save()
            #Generate order number

            yr = int(datetime.date.today().strftime('%Y'))
            dt = int(datetime.date.today().strftime('%d'))
            mt = int(datetime.date.today().strftime('%m'))
            d = datetime.date(yr,mt,dt)
            current_date = d.strftime('%Y%m%d')
            order_number = current_date + str(data.id)
            data.order_number = order_number
            data.save()

            order = Order.objects.get(user=current_user, is_ordered=False, order_number=order_number)
            context = {
                'order': order,
                'cart_items': cart_items,
                'grand_total': grand_total,
                'total': total,
                'tax': tax,
            }
            return render(request,'orders/payments.html', context)
        else:
            print(form.errors)
            return redirect('checkout')

def payments(request):
    from django.conf import settings
    from django.http import HttpResponseForbidden
    if getattr(settings,'PORTFOLIO_DEMO',False):
        return HttpResponseForbidden('Real payments are disabled in the portfolio demo.')
    body = json.loads(request.body)
    order = Order.objects.get(user=request.user,is_ordered=False,order_number=body['orderID'])
    # Store
    payment = Payment(
        user = request.user,
        payment_id = body['transID'],
        payment_method = body['payment_method'],
        amount_paid = order.order_total,
        status = body['status'],

    )
    payment.save()
    order.payment = payment
    order.is_ordered = True
    order.save()

    # Move the cart items to Order Product table
    cart_items = CartItem.objects.filter(user=request.user)

    for item in cart_items:
        orderproduct = OrderProduct()
        orderproduct.order_id = order.id
        orderproduct.payment =payment
        orderproduct.user_id = request.user.id
        orderproduct.product_id = item.product_id
        orderproduct.quantity = item.quantity
        orderproduct.product_price = item.product.price
        orderproduct.ordered = True
        orderproduct.save()

        cart_item = CartItem.objects.get(id=item.id)
        product_variation = cart_item.variations.all()
        orderproduct = OrderProduct.objects.get(id=orderproduct.id)
        orderproduct.variations.set(product_variation)
        orderproduct.save()

        # Reduce the quantity of sold product
        product = Product.objects.get(id=item.product_id)
        product.stock -=item.quantity
        product.save()
    # Clear cart
    CartItem.objects.filter(user=request.user).delete()
    # Send order recieved email to customer
    mail_subject = 'Thank you for your order!'
    message = render_to_string('orders/order_received_email.html', {
        'user': request.user,
        'order': order,
    })
    to_email = request.user.email
    send_email = EmailMessage(mail_subject, message, to=[to_email])
    send_email.send()
    # Send order number and transaction id back to sandData method via JasonResponse
    data = {
        'order_number': order.order_number,
        'transID': payment.payment_id,
    }
    return JsonResponse(data)

@login_required(login_url='login')
def order_complete(request):
    order_number = request.GET.get('order_number')
    transID = request.GET.get('payment_id')

    try:
        order = Order.objects.get(order_number = order_number, is_ordered = True, user=request.user)
        ordered_products = OrderProduct.objects.filter(order_id=order.id)
        subtotal = 0
        for i in ordered_products:
            subtotal += i.product_price * i.quantity

        payment = Payment.objects.get(pk=order.payment_id,payment_id=transID,user=request.user)
        context = {
            'order': order,
            'ordered_products': ordered_products,
            'order_number': order.order_number,
            'transID': payment.payment_id,
            'payment': payment,
            'subtotal': subtotal,
        }
        return render(request, 'orders/order_complete.html',context)
    except (Payment.DoesNotExist, Order.DoesNotExist):
        return redirect('home')

from django.views.decorators.http import require_POST
from django.db import transaction
from django.urls import reverse
from urllib.parse import urlencode

@login_required(login_url='login')
@require_POST
@transaction.atomic
def demo_complete(request):
    from django.conf import settings
    from django.http import HttpResponseForbidden
    from django.contrib import messages
    from django.shortcuts import get_object_or_404
    from decimal import Decimal
    import uuid
    if not getattr(settings,"PORTFOLIO_DEMO",False):
        return HttpResponseForbidden("Simulation is only available in the isolated demo.")
    order=get_object_or_404(Order.objects.select_for_update(),user=request.user,order_number=request.POST.get("order_number"),is_ordered=False)
    items=list(CartItem.objects.filter(user=request.user,is_active=True).select_related("product").prefetch_related("variations"))
    total=sum(Decimal(item.product.price)*item.quantity for item in items)
    tax=(total*Decimal("0.02")).quantize(Decimal("0.01"))
    required={}
    for item in items:
        required[item.product_id]=required.get(item.product_id,0)+item.quantity
    products={p.pk:p for p in Product.objects.select_for_update().filter(pk__in=required)}
    if not items or abs(Decimal(str(order.order_total))-(total+tax))>Decimal("0.005") or any(not products[k].is_available or products[k].stock<v for k,v in required.items()):
        messages.error(request,"Your bag changed. Please review it again.")
        return redirect("cart")
    payment=Payment.objects.create(user=request.user,payment_id="demo-"+uuid.uuid4().hex,payment_method="Demo (no charge)",amount_paid="0.00",status="SIMULATED")
    for item in items:
        row=OrderProduct.objects.create(order=order,payment=payment,user=request.user,product=item.product,quantity=item.quantity,product_price=item.product.price,ordered=True)
        row.variations.set(item.variations.all())
    # No real funds or inventory movements in this demonstration.
    order.payment=payment
    order.is_ordered=True
    order.status="Completed"
    order.save(update_fields=["payment","is_ordered","status","updated_at"])
    CartItem.objects.filter(pk__in=[i.pk for i in items]).delete()
    return redirect(reverse("order_complete")+"?"+urlencode({"order_number":order.order_number,"payment_id":payment.payment_id}))
