from django.contrib import messages, auth
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sites.shortcuts import get_current_site
from django.core.mail import EmailMessage
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.conf import settings
from django.utils.http import url_has_allowed_host_and_scheme
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode

from accounts.forms import RegistrationForm
from accounts.models import Account
from carts.models import Cart, CartItem
from carts.views import _cart_id
import requests

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            phone_number = form.cleaned_data['phone_number']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            username = email.split('@')[0]
            user = Account.objects.create_user(first_name=first_name,last_name=last_name,email=email, username=username,password=password)
            user.phone_number = phone_number
            user.save()

            if getattr(settings,'PORTFOLIO_DEMO',False):
                user.is_active=True
                user.save(update_fields=['is_active'])
                messages.success(request,'Demo account created. You can now sign in.')
                return redirect('login')
            #User ACTIVATION
            current_site = get_current_site(request)
            mail_subject = 'Please activate your account'
            message = render_to_string('accounts/account_verification_email.html', {
                'user': user,
                'domain': current_site,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user)
            })
            to_email = email
            send_email = EmailMessage(mail_subject, message, to=[to_email])
            send_email.send()
            #messages.success(request, 'Thank  You for registering with us. We have sent you a verification email to your email address. Please verify it')

            return redirect('/accounts/login/?command=verification&email='+email)
    else:
        form = RegistrationForm()
    context = {
        'form' : form,
    }
    return render(request,'accounts/register.html',context)

def login(request):
    if request.method =='POST':
        email = request.POST['email']
        password = request.POST['password']


        user = auth.authenticate(email=email,password=password)
        if user is not None:
            from django.db import transaction
            with transaction.atomic():
                guest_cart=Cart.objects.filter(cart_id=_cart_id(request)).first()
                if guest_cart:
                    for guest in CartItem.objects.filter(cart=guest_cart,user__isnull=True).prefetch_related("variations"):
                        desired={v.pk for v in guest.variations.all()}
                        match=next((x for x in CartItem.objects.filter(user=user,product=guest.product,is_active=True).prefetch_related("variations") if {v.pk for v in x.variations.all()}==desired),None)
                        if match:
                            match.quantity=min(guest.product.stock,match.quantity+guest.quantity)
                            match.save(update_fields=["quantity"])
                            guest.delete()
                        else:
                            guest.user=user
                            guest.cart=None
                            guest.save(update_fields=["user","cart"])
            auth.login(request,user)
            messages.success(request,'You are now logged in')
            url = request.META.get('HTTP_REFERER')
            try:
                query = requests.utils.urlparse(url).query

                params = dict(x.split('=') for x in query.split('&'))
                if 'next' in params:
                    nextPage = params['next']
                    return redirect(nextPage if url_has_allowed_host_and_scheme(nextPage, allowed_hosts={request.get_host()}, require_https=request.is_secure()) else 'dashboard')

            except:
                pass
            return redirect('dashboard')

        else:
            messages.error(request,'Invalid login credentials')
            return redirect('login')
    return render(request,'accounts/login.html')

@login_required(login_url='login')
def logout(request):
    auth.logout(request)
    messages.success(request,'Your are logged out')
    return redirect('login')

def activate(request,uidb64,token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = Account._default_manager.get(pk=uid)
    except(TypeError,ValueError,OverflowError,Account.DoesNotExist):
        user = None
    if user is not None and default_token_generator.check_token(user, token):
        user.is_active =True
        user.save()
        messages.success(request, "Congratulations! Tour account is activated.")
        return redirect('login')
    else:
        messages.error(request,'Invalid activation link')
        return redirect('register')

@login_required(login_url='login')
def dashboard(request):
    from orders.models import Order
    orders=Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request,'accounts/dashboard.html',{'orders':orders})

def forgotPassword(request):
    if request.method =='POST':
        email = request.POST['email']
        if Account.objects.filter(email=email).exists():
            user = Account.objects.get(email__exact=email)

            current_site = get_current_site(request)
            mail_subject = 'Reset your password'
            message = render_to_string('accounts/reset_password_email.html', {
                'user': user,
                'domain': current_site,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user)
            })
            to_email = email
            send_email = EmailMessage(mail_subject, message, to=[to_email])
            send_email.send()

            messages.success(request,'Password reset email has been sent to your email address.')
            return redirect('login')
        else:
            messages.error(request,'Account does not exist!')
            return redirect('forgotPassword')

    return render(request,'accounts/forgotPassword.html')

def resetpassword_validate(request, uidb64,token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = Account._default_manager.get(pk=uid)
    except(TypeError,ValueError,OverflowError,Account.DoesNotExist):
        user = None
    if user is not None and default_token_generator.check_token(user, token):
        request.session['uid'] = uid
        messages.success(request,'Please reset youe password')
        return redirect('resetPassword')
    else:
        messages.error(request,'This link has expired!')
        return redirect('login')

def resetPassword(request):
    if request.method =='POST':
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']

        if password == confirm_password:
            uid = request.session.get('uid')
            user = Account.objects.get(pk=uid)
            user.set_password(password)
            user.save()
            messages.success(request,'Password reset successful')
            return redirect('login')

        else:
            messages.error(request,'Password do not match!')
            return redirect('resetPassword')
    else:
        return render(request,'accounts/resetPassword.html')