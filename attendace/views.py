from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login

def login_view(request):
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user is not None:
            login(request, user)
            return redirect('success_page')  
        else:
            return render(request, 'login.html', {'error': 'Username atau password salah.'})
    return render(request, 'login.html')
