from flask import Flask, request, render_template, redirect, url_for, flash
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from config import Config
from models import db, User

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
mail = Mail(app)
serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])

with app.app_context():
    db.create_all()

@app.route("/", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        if User.query.filter_by(email=email).first():
            flash("Email already exists", "error")
            return redirect(url_for("signup"))

        user = User(email=email, password=password)
        db.session.add(user)
        db.session.commit()

        token = serializer.dumps(email, salt="email-confirm")
        verify_link = url_for("verify_email", token=token, _external=True)

        msg = Message("Confirm Your Email", recipients=[email])
        msg.body = f"Click this link to verify your email: {verify_link}"
        mail.send(msg)

        flash("Verification email sent! Check your inbox.", "info")
        return redirect(url_for("signup"))

    return render_template("signup.html")

@app.route("/verify/<token>")
def verify_email(token):
    try:
        email = serializer.loads(token, salt="email-confirm", max_age=3600)
    except SignatureExpired:
        return "<h1>Link expired!</h1>"
    except BadSignature:
        return "<h1>Invalid token!</h1>"

    user = User.query.filter_by(email=email).first_or_404()
    if user.is_verified:
        return "<h1>Email already verified!</h1>"

    user.is_verified = True
    db.session.commit()
    return render_template("success.html", email=email)

if __name__ == "__main__":
    app.run(debug=True)
