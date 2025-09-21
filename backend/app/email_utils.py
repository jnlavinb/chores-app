# backend/app/email_utils.py

import os
import resend

# --- Configuración del Cliente de Correo ---
# AC 2: Las credenciales se gestionan de forma segura a través de variables de entorno.
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "onboarding@resend.dev") # Un remitente por defecto

if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY

def send_invitation_email(member_email: str, family_name: str, inviting_user_name: str):
    """
    Envía un correo de invitación a un nuevo miembro de la familia.
    
    Args:
        member_email: El correo del nuevo miembro a invitar.
        family_name: El nombre de la familia a la que se le invita.
        inviting_user_name: El nombre del usuario que envía la invitación.
    """
    # Si la clave API no está configurada, la función no hace nada y lo advierte.
    # Esto asegura que la app no falle en entornos de desarrollo o prueba.
    if not RESEND_API_KEY:
        print(f"ADVERTENCIA: RESEND_API_KEY no está configurada. Saltando envío de correo a {member_email}.")
        return

    subject = f"¡{inviting_user_name} te ha invitado a unirte a la familia {family_name} en Chores App!"
    
    body_html = f"""
    <html>
        <body>
            <h2>¡Hola!</h2>
            <p>Has sido invitado por <strong>{inviting_user_name}</strong> para unirte a la familia <strong>{family_name}</strong> en Chores App.</p>
            <p>Para unirte, por favor, haz clic en el siguiente enlace y completa tu registro:</p>
            <a href="http://localhost/signup?email={member_email}" style="display: inline-block; padding: 10px 20px; background-color: #f59e0b; color: #1f2937; text-decoration: none; border-radius: 5px;">
                <strong>Aceptar Invitación</strong>
            </a>
            <p>¡Esperamos verte pronto!</p>
            <p>El equipo de Chores App</p>
        </body>
    </html>
    """

    try:
        params = {
            "from": f"Chores App <{SENDER_EMAIL}>",
            "to": [member_email],
            "subject": subject,
            "html": body_html,
        }
        email = resend.Emails.send(params)
        print(f"Correo de invitación enviado a {member_email}. ID: {email['id']}")
    except Exception as e:
        print(f"ERROR: No se pudo enviar el correo de invitación a {member_email}: {e}")