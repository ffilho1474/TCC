import imaplib
import email
import os
from pathlib import Path
from dotenv import load_dotenv
import ssl 
import datetime

def download_attachments_gmail():
    # 1. Carrega as variáveis do .env
    load_dotenv()
    email_user = os.getenv("GMAIL_USER")
    email_pass = os.getenv("GMAIL_APP_PASSWORD")

    if not email_user or not email_pass:
        print("❌ ERRO: Credenciais do Gmail não encontradas no .env")
        return

    print("🔌 Conectando ao Gmail...")
    
    try:
        # --- Ignorando a inspeção de SSL da rede ---
        contexto = ssl.create_default_context()
        contexto.check_hostname = False
        contexto.verify_mode = ssl.CERT_NONE
        
        # Conectando com o contexto cego
        mail = imaplib.IMAP4_SSL("imap.gmail.com", ssl_context=contexto)
        
        # 2. Conecta ao servidor IMAP do Gmail
        mail.login(email_user, email_pass)
        mail.select("inbox")

        # 3. Busca apenas e-mails NÃO LIDOS dos últimos 30 dias
        hoje = datetime.date.today()
        trinta_dias_atras = hoje - datetime.timedelta(days=30)
        
        # Traduz a data para o formato que o Gmail exige (ex: 01-Feb-2026)
        data_formatada_imap = trinta_dias_atras.strftime("%d-%b-%Y") 
        
        # Junta a regra de não lido (UNSEEN) com a data de corte (SINCE)
        criterio_busca = f'(UNSEEN SINCE "{data_formatada_imap}")'
        status, mensagens = mail.search(None, criterio_busca)

        if status == "OK":
            lista_ids = mensagens[0].split()
            if not lista_ids:
                print("📭 Nenhum e-mail novo com notas fiscais.")
            
            for id_email in lista_ids:
                res, msg_data = mail.fetch(id_email, "(RFC822)")
                msg_bruta = msg_data[0][1]
                msg = email.message_from_bytes(msg_bruta)

                # 4. Procura os anexos
                for part in msg.walk():
                    if part.get_content_maintype() == 'multipart' or part.get('Content-Disposition') is None:
                        continue

                    nome_arquivo = part.get_filename()
                    
                    # 5. Se for um PDF, faz o download
                    if nome_arquivo and nome_arquivo.lower().endswith('.pdf'):
                        # Define o caminho dinâmico para a pasta Anexos na raiz do projeto
                        base_dir = Path(__file__).resolve().parent.parent
                        pasta_anexos = base_dir / "Anexos"
                        pasta_anexos.mkdir(parents=True, exist_ok=True) # Cria a pasta se não existir
                        
                        caminho_salvar = pasta_anexos / nome_arquivo
                        
                        with open(caminho_salvar, "wb") as f:
                            f.write(part.get_payload(decode=True))
                        print(f"📥 Anexo baixado com sucesso: {nome_arquivo}")

        # 6. Fecha a conexão
        mail.close()
        mail.logout()

    except Exception as e:
        print(f"❌ Erro ao conectar ou baixar do Gmail: {e}")

if __name__ == "__main__":
    download_attachments_gmail()