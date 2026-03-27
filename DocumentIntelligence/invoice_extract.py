import base64
from pathlib import Path
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
from DocumentIntelligence.utility import client, load_file_as_base64


def _get_field_value(field):
    """
    Extrai o valor real de um campo retornado pelo Azure Document Intelligence,
    tratando diferentes tipos de objetos (DocumentField, dict, etc.).
    """
    if field is None:
        return ""
    # Se for um objeto com atributo 'content'
    if hasattr(field, "content") and getattr(field, "content"):
        return getattr(field, "content")
    # Se for um objeto com atributo 'value'
    if hasattr(field, "value") and getattr(field, "value"):
        return getattr(field, "value")
    # Se for dicionário
    if isinstance(field, dict):
        return field.get("content") or field.get("value") or ""
    # Caso seja valor simples
    return str(field)


def extract_invoice_data(file_path: str, model_id: str = "modelo_tcc_v1") -> dict:
    """
    Extrai dados de uma nota fiscal de serviço usando o modelo customizado do Azure Document Intelligence.
    Retorna os campos definidos no treinamento do modelo.

    Args:
        file_path (str): Caminho do arquivo PDF.
        model_id (str): ID do modelo customizado no Azure.

    Returns:
        dict: Dados estruturados com os campos personalizados.
    """
    document_intelligence_client = client()

    file_base64 = load_file_as_base64(file_path)
    poller = document_intelligence_client.begin_analyze_document(
        model_id,
        {"base64Source": file_base64},
        locale="pt-BR"
    )

    result = poller.result()

    if not result.documents:
        raise ValueError("Nenhum documento detectado no arquivo.")

    document = result.documents[0]
    fields = document.fields

    # Usa a função segura para pegar o valor de cada campo
    data = {
        "numerodanota": _get_field_value(fields.get("numerodanota")),
        "valordanota": _get_field_value(fields.get("valordanota")),
        "datadeemissao": _get_field_value(fields.get("datadeemissao")),
        "fornecedor": _get_field_value(fields.get("fornecedor")),
        "mesdopagamento": _get_field_value(fields.get("mesdopagamento")),
        "descricaodoservico": _get_field_value(fields.get("descricaodoservico")),
        "datadevencimento": _get_field_value(fields.get("datadevencimento")),
    }
    
    # --- Transformação: Derivar o Mês de Pagamento a partir da Data de Emissão ---
    if "datadeemissao" in data and data["datadeemissao"]:
        data_str = data["datadeemissao"]
        try:
            # Espera que a data venha no formato DD/MM/AAAA
            partes = data_str.split("/")
            if len(partes) == 3:
                mes = partes[1]
                ano = partes[2]
                    
                meses_nome = {
                    "01": "Janeiro", "02": "Fevereiro", "03": "Março", "04": "Abril",
                    "05": "Maio", "06": "Junho", "07": "Julho", "08": "Agosto",
                    "09": "Setembro", "10": "Outubro", "11": "Novembro", "12": "Dezembro"
                }
                    
                nome_do_mes = meses_nome.get(mes, mes)
                data["mesdopagamento"] = f"{nome_do_mes}/{ano}"
        except Exception as e:
                print(f"⚠️ Aviso: Não foi possível derivar o mês de pagamento. Erro: {e}")
                if "mesdopagamento" not in data:
                    data["mesdopagamento"] = "Mês não identificado"
    elif "mesdopagamento" not in data:
        data["mesdopagamento"] = "Data não extraída"
        # -----------------------------------------------------------------------------

    return data
