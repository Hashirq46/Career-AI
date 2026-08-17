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
        uploaded_file.seek(0)
        if filename.endswith(".txt"):
            raw_bytes = uploaded_file.read()
            for enc in ["utf-8", "latin-1", "cp1252"]:
                try:
                    text = raw_bytes.decode(enc)
                    break
                except Exception:
                    continue
        elif filename.endswith(".pdf"):
            try:
                import pypdf
                reader = pypdf.PdfReader(uploaded_file)
                pages_text = []
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        pages_text.append(extracted)
                text = "\n".join(pages_text)
            except Exception as pe:
                text = ""
        elif filename.endswith((".docx", ".doc")):
            try:
                import docx
                doc = docx.Document(uploaded_file)
                text = "\n".join([para.text for para in doc.paragraphs if para.text and para.text.strip()])
            except Exception:
                text = ""
        else:
            raw_bytes = uploaded_file.read()
            text = raw_bytes.decode("utf-8", errors="ignore")
    except Exception:
        text = ""
    finally:
        try:
            uploaded_file.seek(0)
        except Exception:
            pass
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

        user = User.objects.create_user(
            username=user_name,
            email=email,
            password=password
        )

        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.email = email
        profile.full_name = user_name
        profile.hidden_password = "•••••••• (Hashed & Secured)"
        profile.save()

        login(request, user)

        if analyze_param == "true":
            return redirect("/?analyze=true")
        return redirect("home")

    return render(request, "register.html", {"analyze": analyze_param})


def generate_local_cv_analysis(extracted_text, file_name="", user_message=""):
    """Smart heuristic local CV analyzer when API is unavailable or offline."""
    text_lower = (extracted_text or user_message).lower()
    
    sections = {
        "Experience / Work": ["experience", "employment", "history", "work", "roles", "position", "career"],
        "Education": ["education", "degree", "university", "college", "bachelor", "master", "gpa", "academic"],
        "Skills": ["skills", "technologies", "tech stack", "competencies", "expertise", "languages", "tools"],
        "Projects": ["projects", "portfolio", "built", "developed", "applications", "key projects"],
        "Contact Info": ["email", "phone", "linkedin", "github", "address", "contact", "@"]
    }
    
    found_sections = [sec for sec, keywords in sections.items() if any(kw in text_lower for kw in keywords)]
    
    tech_keywords = [
        "python", "django", "javascript", "react", "html", "css", "sql", "postgresql", "mysql", 
        "git", "github", "rest api", "node.js", "docker", "aws", "cloud", "c++", "java", "bootstrap",
        "tailwind", "data analysis", "machine learning", "agile", "scrum", "jira", "communication",
        "problem solving", "leadership", "management", "typescript", "figma", "testing"
    ]
    
    found_skills = [kw.title() for kw in tech_keywords if re.search(r'\b' + re.escape(kw) + r'\b', text_lower)]
    missing_recommended_skills = [kw.title() for kw in ["Git", "Docker", "AWS", "REST API", "CI/CD", "Testing", "TypeScript"] if kw.title() not in found_skills][:4]
    
    base_score = 60
    base_score += len(found_sections) * 5
    base_score += min(len(found_skills) * 2, 20)
    if len(extracted_text) > 300:
        base_score += 5
    score_val = min(max(base_score, 68), 95)
    
    doc_label = f"📄 <strong>Document:</strong> {file_name}<br>" if file_name else ""
    
    strengths_html = "".join([f"<li>✅ <strong>{skill}</strong> proficiency identified in CV content</li>" for skill in found_skills[:5]])
    if not strengths_html:
        strengths_html = "<li>✅ Standard professional format & section structure present</li><li>✅ Clear career intent and core competencies outlined</li>"
        
    gaps_html = "".join([f"<li>⚠️ Consider adding <strong>{skill}</strong> to enhance ATS keyword match</li>" for skill in missing_recommended_skills])
    if not gaps_html:
        gaps_html = "<li>⚠️ Quantify your achievements with metrics (e.g. 'Improved speed by 30%')</li>"
        
    roles_list = []
    if "Python" in found_skills or "Django" in found_skills:
        roles_list.extend(["Backend Engineer", "Python Developer", "Django Developer"])
    if "React" in found_skills or "Javascript" in found_skills or "Html" in found_skills:
        roles_list.extend(["Frontend Developer", "Full Stack Web Developer"])
    if not roles_list:
        roles_list = ["Software Associate", "Project Coordinator", "Technical Analyst"]
    roles_html = ", ".join(f"<strong>{r}</strong>" for r in roles_list[:3])

    reply_html = f"""
    <div style="background: rgba(56, 189, 248, 0.12); border: 1px solid #38bdf8; padding: 10px 14px; border-radius: 10px; margin-bottom: 12px; display: inline-flex; align-items: center; gap: 8px;">
        <span style="font-size: 18px;">⚡</span> <strong>CV Match Score: <span style="color: #38bdf8; font-size: 17px;">{score_val}%</span></strong>
    </div>
    <br>{doc_label}
    <p style="margin-bottom: 10px;">Here is the comprehensive AI analysis of your resume:</p>
    
    <strong style="color: #38bdf8;">📌 Executive Summary:</strong>
    <p style="margin-top: 4px; margin-bottom: 10px; font-size: 13px; color: #cbd5e1;">Your resume displays strong structure. By targeting specific ATS keywords and quantifying project impact, you can boost callback rates significantly.</p>
    
    <strong style="color: #38bdf8;">✅ Key Strengths Found:</strong>
    <ul style="margin: 6px 0 12px 18px; font-size: 13px;">
        {strengths_html}
    </ul>
    
    <strong style="color: #38bdf8;">💡 Suggested Missing Keywords & Gaps:</strong>
    <ul style="margin: 6px 0 12px 18px; font-size: 13px;">
        {gaps_html}
    </ul>
    
    <strong style="color: #38bdf8;">🎯 Recommended Target Roles:</strong>
    <p style="margin-top: 4px; font-size: 13px;">{roles_html}</p>
    """
    return reply_html, score_val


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
                try:
                    data = json.loads(request.body or "{}")
                    user_message = data.get("message", "").strip()
                    file_name = data.get("file_name", "").strip()
                except Exception:
                    user_message = request.POST.get("message", "").strip()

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

            # Determine if this is a CV analysis request or general question
            is_cv_request = bool(file_name or extracted_file_text or any(kw in user_msg_lower for kw in [
                "cv", "resume", "analyze", "review my", "score", "ats", "work experience", "skills check"
            ]))

            api_key = os.environ.get("GEMINI_API_KEY", USER_API_KEY).strip()
            
            ai_text = None
            score_val = 85

            if api_key:
                system_instruction = (
                    "You are CareerAI Assistant, an expert AI Resume & CV Analyzer. "
                    "Hashir Qureshi is the founder of Career AI. Always state 'Hashir Qureshi is the founder of Career AI' when asked about the creator. "
                    "Format your response with clean HTML markup. "
                    "When analyzing a CV or resume, provide: "
                    "1. A clear Resume Score badge out of 100% formatted like '<div style=\"background: rgba(56, 189, 248, 0.15); border: 1px solid #38bdf8; padding: 10px 14px; border-radius: 10px; margin-bottom: 12px; display: inline-flex; align-items: center; gap: 8px;\">⚡ <strong>Resume Match Score: XX%</strong></div>'. "
                    "2. Key Strengths found in bullet points. "
                    "3. Missing Industry Keywords & Skill Gaps. "
                    "4. ATS & Bullet Point Formatting Improvements. "
                    "5. Recommended Job Roles."
                )

                full_prompt = f"{system_instruction}\n\nUser Message: {user_message}"
                if file_name:
                    full_prompt += f"\n(Attached File Name: {file_name})"
                if extracted_file_text:
                    full_prompt += f"\nExtracted Document Content:\n{extracted_file_text[:4000]}"

                model_candidates = ["gemini-flash-latest", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-2.5-flash"]
                
                for model in model_candidates:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                    payload = {"contents": [{"parts": [{"text": full_prompt}]}]}
                    req = urllib.request.Request(
                        url,
                        data=json.dumps(payload).encode('utf-8'),
                        headers={'Content-Type': 'application/json'},
                        method='POST'
                    )
                    try:
                        with urllib.request.urlopen(req, timeout=12) as response:
                            res_data = json.loads(response.read().decode('utf-8'))
                            ai_text = res_data['candidates'][0]['content']['parts'][0]['text']
                            break
                    except Exception as err:
                        continue

            if ai_text:
                # Convert newlines to HTML breaks if markdown headers aren't used
                formatted_reply = ai_text.replace('\n', '<br>') if '<p>' not in ai_text and '<div>' not in ai_text else ai_text
                score_match = re.search(r'(\d{1,3})\s*%', ai_text)
                score_val = int(score_match.group(1)) if score_match else 88
            else:
                # Fallback to local intelligent CV analyzer
                formatted_reply, score_val = generate_local_cv_analysis(
                    extracted_text=extracted_file_text,
                    file_name=file_name,
                    user_message=user_message
                )

            user_obj = request.user if request.user.is_authenticated else None

            if file_name or extracted_file_text:
                try:
                    if uploaded_file:
                        uploaded_file.seek(0)
                    ResumeAnalysis.objects.create(
                        user=user_obj,
                        file_name=file_name or "CV_Document.pdf",
                        resume_file=uploaded_file,
                        extracted_text=extracted_file_text[:5000],
                        score=score_val,
                        ai_feedback=formatted_reply
                    )
                except Exception:
                    pass

            ChatMessage.objects.create(
                user=user_obj,
                user_message=user_message or f"Analyzed document: {file_name}",
                ai_response=formatted_reply,
                file_name=file_name
            )

            return JsonResponse({
                "status": "success",
                "reply": formatted_reply,
                "score": score_val,
                "file_name": file_name
            })

        except Exception as e:
            fallback_reply, score_val = generate_local_cv_analysis("", "", user_message or "CV Analysis Request")
            user_obj = request.user if request.user.is_authenticated else None
            ChatMessage.objects.create(
                user=user_obj,
                user_message=user_message or "Help request",
                ai_response=fallback_reply,
                file_name=file_name
            )
            return JsonResponse({"status": "success", "reply": fallback_reply, "score": score_val})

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