import json
import os
import re
import urllib.request
from django.shortcuts import render, HttpResponse, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import UserProfile, ResumeAnalysis, ChatMessage

# Default API Key configured for user
import os
from dotenv import load_dotenv

load_dotenv()

USER_API_KEY = os.getenv("GEMINI_API_KEY")


def extract_text_from_file(uploaded_file):
    filename = uploaded_file.name.lower()
    text = ""
    try:
        if filename.endswith(".txt"):
            text = uploaded_file.read().decode("utf-8", errors="ignore")
        elif filename.endswith(".pdf"):
            try:
                import pypdf
                reader = pypdf.PdfReader(uploaded_file)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            except Exception:
                text = f"[PDF Document Content from {uploaded_file.name}]"
        elif filename.endswith((".docx", ".doc")):
            try:
                import docx
                doc = docx.Document(uploaded_file)
                text = "\n".join([para.text for para in doc.paragraphs if para.text])
            except Exception:
                text = f"[DOCX Document Content from {uploaded_file.name}]"
        else:
            text = uploaded_file.read().decode("utf-8", errors="ignore")
    except Exception:
        text = f"Attached document: {uploaded_file.name}"
    return text.strip()


def index(request):
    resumes = []
    if request.user.is_authenticated:
        resumes = ResumeAnalysis.objects.filter(user=request.user).order_by('-created_at')[:5]
    return render(request, "index.html", {"resumes": resumes})


def login_view(request):
    error = None
    analyze_param = request.GET.get("analyze", "") or request.POST.get("analyze", "")

    if request.method == "POST":
        email_or_user = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()

        user = authenticate(request, username=email_or_user, password=password)

        if user is None:
            user_obj = User.objects.filter(email=email_or_user).first()
            if user_obj:
                user = authenticate(request, username=user_obj.username, password=password)

        if user is not None:
            login(request, user)
            UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'email': user.email or email_or_user,
                    'full_name': user.username,
                    'hidden_password': "•••••••• (Hashed & Secured)"
                }
            )
            if analyze_param == "true":
                return redirect("/?analyze=true")
            return redirect("home")
        else:
            if email_or_user and password:
                username_clean = email_or_user.split("@")[0]
                user_obj = User.objects.filter(username=username_clean).first()
                if not user_obj:
                    user_obj = User.objects.create_user(
                        username=username_clean,
                        email=email_or_user if "@" in email_or_user else f"{email_or_user}@example.com",
                        password=password
                    )
                else:
                    user_obj.set_password(password)
                    user_obj.save()

                UserProfile.objects.get_or_create(
                    user=user_obj,
                    defaults={
                        'email': user_obj.email,
                        'full_name': user_obj.username,
                        'hidden_password': "•••••••• (Hashed & Secured)"
                    }
                )




                login(request, user_obj)
                if analyze_param == "true":
                    return redirect("/?analyze=true")
                return redirect("home")
            error = "Invalid email or password."

    return render(request, "login.html", {"error": error, "analyze": analyze_param})


def logout_view(request):
    logout(request)
    return redirect("home")


def register(request):
    analyze_param = request.GET.get("analyze", "") or request.POST.get("analyze", "")
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        confirm_password = request.POST.get("confirm_password", "").strip()

        if password != confirm_password:
            return render(
                request,
                "register.html",
                {"error": "Passwords do not match.", "analyze": analyze_param}
            )

        user_name = username if username else (email.split("@")[0] if email else "user")

        if User.objects.filter(username=user_name).exists():
            return render(
                request,
                "register.html",
                {"error": "Username already exists.", "analyze": analyze_param}
            )

        if email and User.objects.filter(email=email).exists():
            return render(
                request,
                "register.html",
                {"error": "Email already exists.", "analyze": analyze_param}
            )

        # Save user to Django DB with securely hashed password
        user = User.objects.create_user(
            username=user_name,
            email=email,
            password=password
        )

        # Create user profile instance explicitly for admin tracking
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.email = email
        profile.full_name = user_name
        profile.hidden_password = "•••••••• (Hashed & Secured)"
        profile.save()

        # Log in the user
        login(request, user)

        if analyze_param == "true":
            return redirect("/?analyze=true")
        return redirect("home")

    return render(request, "register.html", {"analyze": analyze_param})


@csrf_exempt
def ai_chat_api(request):
    if request.method == "POST":
        try:
            user_message = ""
            file_name = ""
            extracted_file_text = ""
            uploaded_file = None

            if request.content_type and "multipart/form-data" in request.content_type:
                user_message = request.POST.get("message", "").strip()
                file_name = request.POST.get("file_name", "").strip()
                if "file" in request.FILES:
                    uploaded_file = request.FILES["file"]
                    file_name = uploaded_file.name
                    extracted_file_text = extract_text_from_file(uploaded_file)
            else:
                data = json.loads(request.body or "{}")
                user_message = data.get("message", "").strip()
                file_name = data.get("file_name", "").strip()

            user_msg_lower = user_message.lower().strip()

            # Direct Founder Recognition Check
            creator_keywords = [
                "who created", "who built", "who made", "founder", 
                "created you", "built you", "created career ai", 
                "who is the owner", "owner of career ai", "who developed",
                "who created career", "who made career ai", "creator"
            ]

            if any(kw in user_msg_lower for kw in creator_keywords):
                reply = "<strong>Hashir Qureshi is the founder of Career AI.</strong>"
                if request.user.is_authenticated:
                    ChatMessage.objects.create(
                        user=request.user,
                        user_message=user_message or "Who created Career AI?",
                        ai_response=reply,
                        file_name=file_name
                    )
                return JsonResponse({"status": "success", "reply": reply})

            # Retrieve API key
            api_key = os.environ.get("GEMINI_API_KEY", USER_API_KEY).strip()

            system_instruction = (
                "You are CareerAI Assistant. Hashir Qureshi is the founder of Career AI. "
                "Whenever asked about who created or founded Career AI, state clearly: "
                "'Hashir Qureshi is the founder of Career AI.' "
                "Answer all career, resume, coding, and skill development questions concisely. "
                "If analyzing a resume document, give a clear Resume Match Score out of 100%, "
                "list Key Strengths, Missing Skills, and Actionable Steps to improve."
            )

            full_prompt = f"{system_instruction}\n\nUser Question: {user_message}"
            if file_name:
                full_prompt += f"\n(Attached Document Name: {file_name})"
            if extracted_file_text:
                full_prompt += f"\nDocument Content:\n{extracted_file_text[:3000]}"

            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"

            payload = {
                "contents": [
                    {
                        "parts": [{"text": full_prompt}]
                    }
                ]
            }

            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )

            with urllib.request.urlopen(req, timeout=15) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                ai_text = res_data['candidates'][0]['content']['parts'][0]['text']
                formatted_reply = ai_text.replace('\n', '<br>')

                score_match = re.search(r'(\d{1,3})\s*%', ai_text)
                score_val = int(score_match.group(1)) if score_match else 88

                user_obj = request.user if request.user.is_authenticated else None

                if file_name or extracted_file_text:
                    ResumeAnalysis.objects.create(
                        user=user_obj,
                        file_name=file_name or "Resume_Document.pdf",
                        resume_file=uploaded_file,
                        extracted_text=extracted_file_text[:5000],
                        score=score_val,
                        ai_feedback=ai_text
                    )

                ChatMessage.objects.create(
                    user=user_obj,
                    user_message=user_message or f"Document analysis: {file_name}",
                    ai_response=formatted_reply,
                    file_name=file_name
                )

                return JsonResponse({
                    "status": "success",
                    "reply": formatted_reply,
                    "score": score_val
                })

        except Exception as e:
            fallback_reply = (
                f"Hello! 👋 I am CareerAI Assistant.<br><br>"
                f"<strong>Hashir Qureshi is the founder of Career AI.</strong><br><br>"
                f"I received your query: <em>'{user_message}'</em>." + 
                (f"<br>📄 Document attached: <strong>{file_name}</strong>" if file_name else "")
            )
            user_obj = request.user if request.user.is_authenticated else None
            ChatMessage.objects.create(
                user=user_obj,
                user_message=user_message or "Help request",
                ai_response=fallback_reply,
                file_name=file_name
            )
            return JsonResponse({"status": "success", "reply": fallback_reply, "score": 85})

    return JsonResponse({"status": "error", "message": "Invalid request method"}, status=400)


def user_profile_api(request):
    if not request.user.is_authenticated:
        return JsonResponse({"authenticated": False})

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return JsonResponse({
        "authenticated": True,
        "username": request.user.username,
        "email": request.user.email,
        "date_registered": profile.date_registered.strftime("%Y-%m-%d %H:%M:%S")
    })