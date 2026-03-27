from pathlib import Path
from datetime import datetime
import shutil
from DocumentIntelligence.invoice_extract import extract_invoice_data
from DocxPython.docxpython import fill_word_template
from GmailApi.baixar_anexos_gmail import download_attachments_gmail

# 1. Baixa os anexos antes de processar
download_attachments_gmail()

# 2. Caminhos principais (Organização Profissional)
base_dir = Path(__file__).resolve().parent
attachments_dir = base_dir / "Anexos"
output_dir = base_dir / "Certificação_Gerada"
pasta_logs = base_dir / "logs_processamento"  # Pasta exclusiva para logs
processed_dir = attachments_dir / "processados"
template_path = base_dir / "DocxPython" / "template" / "template_certificado.docx"

# 3. Criação das pastas de forma segura
for pasta in [output_dir, processed_dir, pasta_logs]:
    pasta.mkdir(parents=True, exist_ok=True)

# 4. Configuração do Log
data_hora_str = datetime.now().strftime('%Y%m%d_%H%M%S')
caminho_log = pasta_logs / f"log_processamento_{data_hora_str}.txt"

print(f"🚀 Iniciando processamento... Log em: {caminho_log.name}")

# Usamos um único 'with' para manter o log aberto durante todo o processo
with open(caminho_log, "a", encoding="utf-8") as log:
    log.write(f"=== LOG DE PROCESSAMENTO - {datetime.now()} ===\n\n")
    
    # Busca os PDFs na pasta de anexos
    arquivos_pdf = list(attachments_dir.glob("*.pdf"))
    
    if not arquivos_pdf:
        print("📭 Nenhum PDF novo para processar.")
        log.write("Aviso: Nenhum PDF encontrado para processamento.\n")

    for pdf_path in arquivos_pdf:
        try:
            print(f"📄 Processando: {pdf_path.name}")
            log.write(f"Iniciando: {pdf_path.name}\n")

            # Extrai os dados da nota via Azure Document Intelligence [cite: 260]
            invoice_data = extract_invoice_data(str(pdf_path))

            # Define o nome e caminho do Word de saída
            output_name = f"{pdf_path.stem}_preenchido.docx"
            output_path = output_dir / output_name

            # Gera o documento Word preenchido (Modelo PGE) [cite: 343]
            fill_word_template(
                data=invoice_data,
                template_path=str(template_path),
                output_path=str(output_path)
            )

            print(f"✅ Sucesso: {output_name}")
            log.write(f"✅ Sucesso: {output_name} gerado em {output_dir.name}\n")

            # Move o PDF original para manter a organização [cite: 264, 346]
            dest_path = processed_dir / pdf_path.name
            shutil.move(str(pdf_path), str(dest_path))
            log.write(f"📦 Arquivo movido para: {processed_dir.name}\n\n")

        except Exception as e:
            msg_erro = f"❌ Erro ao processar {pdf_path.name}: {str(e)}"
            print(msg_erro)
            log.write(f"{msg_erro}\n\n")

print("\n🟢 Processamento concluído! Verifique as pastas de saída e logs.")