import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
from datetime import date
from tkinter import messagebox
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os # Importar módulo os para verificar a existência do arquivo
from PIL import Image as PIL_Image, ImageTk # Importar Image de Pillow como PIL_Image
import sys # Importar módulo sys

# Função auxiliar para obter o caminho de recurso em ambiente PyInstaller
def resource_path(relative_path):
    """Obtém o caminho absoluto para o recurso, funciona para dev e para PyInstaller"""
    try:
        # PyInstaller cria um temp folder e armazena o caminho em _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

# Registrar as fontes
pdfmetrics.registerFont(TTFont('Roboto', resource_path('Roboto-Regular.ttf')))
pdfmetrics.registerFont(TTFont('Roboto-Bold', resource_path('Roboto-Bold.ttf')))

# Lista para armazenar os itens do orçamento
itens_orcamento = []

# Função para calcular o total geral
def calcular_total_geral():
    total = 0
    for item in itens_orcamento:
        try:
            # Certifique-se que quantidade e preco_unitario são strings antes de substituir
            quantidade_str = str(item.get('quantidade', '0')).replace(',', '.')
            preco_unitario_str = str(item.get('preco_unitario', '0')).replace(',', '.')

            quantidade = float(quantidade_str)
            preco_unitario = float(preco_unitario_str)
            total += quantidade * preco_unitario
        except ValueError:
            # Ignora itens com valores inválidos no cálculo total
            pass
    
    # Aplicar desconto se houver
    try:
        valor = entry_desconto.get().strip()
        if not valor:  # Se o campo estiver vazio, não aplica desconto
            pass
        else:
            valor = valor.replace(',', '.')
            desconto = float(valor)
            tipo_desconto = combo_tipo_desconto.get()
            
            if tipo_desconto == "Porcentagem (%)" and desconto > 0:
                total = total * (1 - desconto/100)
            elif tipo_desconto == "Valor Fixo (R$)" and desconto > 0:
                total = max(0, total - desconto)  # Evita total negativo
    except ValueError:
        pass  # Se o valor do desconto for inválido, ignora o desconto
    
    # Formatar para moeda brasileira (R$ X.XXX,XX)
    label_total_geral_valor.config(text=f"R$ {total:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))

# Função para formatar CPF ou CNPJ
def formatar_documento(tipo, numero):
    # Remover caracteres não numéricos
    numero_limpo = ''.join(filter(str.isdigit, numero))

    if tipo == "CPF":
        # Formato: XXX.XXX.XXX-XX
        if len(numero_limpo) == 11:
            return f"{numero_limpo[:3]}.{numero_limpo[3:6]}.{numero_limpo[6:9]}-{numero_limpo[9:]}"
        else:
            return numero # Retorna o número original se não tiver o tamanho correto
    elif tipo == "CNPJ":
        # Formato: XX.XXX.XXX/XXXX-XX
        if len(numero_limpo) == 14:
            return f"{numero_limpo[:2]}.{numero_limpo[2:5]}.{numero_limpo[5:8]}/{numero_limpo[8:12]}-{numero_limpo[12:]}"
        else:
            return numero # Retorna o número original se não tiver o tamanho correto
    else:
        return numero # Retorna o número original para outros tipos ou vazio

# Função para adicionar item à lista e à Treeview
def adicionar_item():
    tipo_item = combo_tipo_item.get()
    descricao_adicional = entry_item_descricao_adicional.get()
    quantidade = entry_item_quantidade.get()
    preco_unitario = entry_item_preco_unitario.get()

    # Validar se os campos obrigatórios estão preenchidos (tipo, quantidade, preco)
    if not tipo_item or not quantidade or not preco_unitario:
        messagebox.showwarning("Campos Faltando", "Por favor, preencha Tipo, Quantidade e Preço Unitário.")
        return

    # Validar se quantidade e preco são números
    try:
        # Lidar com vírgula como separador decimal para validação
        float(quantidade.replace(',', '.'))
        float(preco_unitario.replace(',', '.'))
    except ValueError:
        messagebox.showwarning("Entrada Inválida", "Quantidade e Preço Unitário devem ser números.")
        return

    # Calcular o total do item
    try:
        quantidade_float = float(quantidade.replace(',', '.'))
        preco_unitario_float = float(preco_unitario.replace(',', '.'))
        total_item = quantidade_float * preco_unitario_float
        # Formatar o total do item para moeda brasileira (X.XXX,XX)
        total_item_str = f"{total_item:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    except ValueError:
         total_item_str = "Erro" # Em caso de erro, exibir "Erro"

    # Adicionar item à lista (usaremos essa lista para gerar o PDF)
    # Usamos len(itens_orcamento) como ID temporário. Ele será re-indexado na remoção.
    item_data = {
        "id": len(itens_orcamento), # Usar um ID baseado no índice para facilitar remoção
        "item_numero": len(itens_orcamento) + 1, # Número sequencial para exibição
        "tipo_item": tipo_item, # Armazenar o tipo de item
        "descricao_adicional": descricao_adicional, # Armazenar a descrição adicional separadamente
        "quantidade": quantidade,
        "preco_unitario": preco_unitario,
        "total": total_item_str # Armazenar o total formatado
    }
    itens_orcamento.append(item_data)

    # Adicionar item à Treeview para exibição (a descrição aqui não precisa do <br/>)
    # A descrição na Treeview combina o tipo e a descrição adicional
    if descricao_adicional:
        descricao_treeview = f"{tipo_item} - {descricao_adicional}"
    else:
        descricao_treeview = tipo_item

    tree_itens.insert("", tk.END, values=(item_data['item_numero'], descricao_treeview, item_data['quantidade'], item_data['preco_unitario'], item_data['total']), iid=str(item_data['id'])) # Usar string para o iid

    # Limpar os campos de entrada do item
    # combo_tipo_item.set('') # Pode limpar se quiser forçar nova seleção
    entry_item_descricao_adicional.delete(0, tk.END)
    entry_item_quantidade.delete(0, tk.END)
    entry_item_preco_unitario.delete(0, tk.END)
    # Não limpar combo_tipo_item para agilizar a entrada de itens do mesmo tipo

    # Recalcular o total geral
    calcular_total_geral()

# Função para remover item(ns) selecionado(s) da Treeview e da lista
def remover_item():
    selected_items_iid = tree_itens.selection() # Obtém os IDs (string) dos itens selecionados
    if not selected_items_iid:
        messagebox.showwarning("Nenhum Item Selecionado", "Por favor, selecione um item para remover.")
        return

    # Convert IDs de volta para int e remover da lista de trás para frente
    itens_a_remover_ids = [int(iid) for iid in selected_items_iid]
    itens_a_remover_ids.sort(reverse=True)

    # Remover da lista pelo ID
    # Cria uma nova lista excluindo os itens com os IDs a remover
    itens_orcamento[:] = [item for item in itens_orcamento if item.get('id') not in itens_a_remover_ids]

    # Remover da Treeview pelos IDs selecionados
    for iid in selected_items_iid:
         tree_itens.delete(iid)

    # Reenumerar os itens restantes na lista e atualizar a Treeview
    # Limpa a Treeview e reinserir os itens da lista atualizada para garantir a ordem e numeração
    tree_itens.delete(*tree_itens.get_children())
    for i, item in enumerate(itens_orcamento):
        item['id'] = i
        item['item_numero'] = i + 1
        # Recriar a descrição para exibição na Treeview
        descricao_treeview = item['tipo_item']
        if item['descricao_adicional']:
             descricao_treeview = f"{item['tipo_item']} - {item['descricao_adicional']}"

        tree_itens.insert("", tk.END, values=(item['item_numero'], descricao_treeview, item['quantidade'], item['preco_unitario'], item['total']), iid=str(item['id']))

    # Recalcular o total geral
    calcular_total_geral()


# Função para gerar o PDF usando ReportLab
def gerar_pdf_com_reportlab(dados_cliente, dados_gerais, itens, filepath):
    print("Iniciando geração do PDF...")
    print(f"Caminho do arquivo: {filepath}")
    
    # Definir margens (ajuste se necessário)
    margin = 0.7*inch
    doc = SimpleDocTemplate(filepath, pagesize=letter,
                            leftMargin=margin, rightMargin=margin,
                            topMargin=margin, bottomMargin=margin)

    elements = []
    styles = getSampleStyleSheet()

    # Função para adicionar rodapé com número da página (agora definida dentro)
    def footer(canvas, doc):
        canvas.saveState()
        P = Paragraph(f"Página {doc.page}", styles['RightNormal'])
        P.wrapOn(canvas, doc.width, doc.bottomMargin)
        P.drawOn(canvas, doc.leftMargin, doc.bottomMargin / 2)
        canvas.restoreState()

    # Definir estilos personalizados com a fonte Roboto
    styles.add(ParagraphStyle(name='Centered', alignment=1, spaceAfter=6, fontName='Roboto', fontSize=9))
    styles.add(ParagraphStyle(name='CenteredBold', alignment=1, spaceAfter=14, fontName='Roboto-Bold', fontSize=9))
    styles.add(ParagraphStyle(name='LeftBold', alignment=0, spaceAfter=6, fontName='Roboto-Bold', fontSize=9))
    styles.add(ParagraphStyle(name='RightBold', alignment=2, spaceAfter=6, fontName='Roboto-Bold', fontSize=12))
    styles.add(ParagraphStyle(name='LeftNormal', alignment=0, spaceAfter=6, fontName='Roboto', fontSize=9))
    styles.add(ParagraphStyle(name='RightNormal', alignment=2, spaceAfter=6, fontName='Roboto', fontSize=9))
    styles.add(ParagraphStyle(name='RightContact', alignment=2, spaceAfter=0, fontSize=9, fontName='Roboto'))
    styles.add(ParagraphStyle(name='CompanyName', alignment=1, spaceAfter=0, fontName='Roboto-Bold', fontSize=18))
    styles.add(ParagraphStyle(name='CNPJStyle', alignment=1, spaceAfter=12, fontName='Roboto', fontSize=9))
    styles.add(ParagraphStyle(name='ContactLarge', alignment=1, spaceAfter=0, fontName='Roboto-Bold', fontSize=9))
    styles.add(ParagraphStyle(name='RedBold', alignment=2, spaceAfter=0, fontName='Roboto-Bold', fontSize=9, textColor=colors.red))
    styles.add(ParagraphStyle(name='InfoSection', alignment=1, spaceAfter=0, fontName='Roboto-Bold', fontSize=8))

    # --- Cabeçalho com Logo e Informações da Empresa/Orçamento ---
    # Primeiro, vamos criar os elementos que precisam ser centralizados na página
    centralized_elements = [
        Paragraph("<b>ACJ LAJES TRELIÇADAS</b>", styles['CompanyName']),
        Spacer(1, 0.1*inch), # Adicionar um pequeno espaço entre o título e o CNPJ
        Paragraph("CNPJ 00.970.886/0001-04", styles['CNPJStyle']),
    ]

    # Criar uma tabela para os elementos centralizados
    centered_table = Table([[centralized_elements]], colWidths=[7.1*inch])
    centered_style = TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ])
    centered_table.setStyle(centered_style)
    elements.append(centered_table)

    # Agora vamos criar a tabela para o logo e as informações à direita
    col_widths_header_main = [2.5*inch, 4.6*inch]

    # Placeholder para a logo
    logo_relative_path = "logo.png"
    logo_path_abs = resource_path(logo_relative_path)
    print(f"Tentando carregar logo de: {logo_path_abs}")

    if os.path.exists(logo_path_abs):
        try:
            logo = Image(logo_path_abs)
            logo._restrictSize(3.0*inch, 1.5*inch)
            logo_element = logo
            print("Logo carregada com sucesso!")
        except Exception as e:
            print(f"Erro ao carregar logo: {str(e)}")
            logo_element = Paragraph("<b>[ERRO AO CARREGAR LOGO]</b>", styles['CenteredBold'])
    else:
        print(f"Arquivo da logo não encontrado em: {logo_path_abs}")
        logo_element = Paragraph("<b>[ARQUIVO DA LOGO NÃO ENCONTRADO]</b>", styles['CenteredBold'])

    # Placeholder para o ícone do WhatsApp
    whatsapp_icon_relative_path = "whatsapp.png"
    whatsapp_icon_path_abs = resource_path(whatsapp_icon_relative_path)
    print(f"Tentando carregar ícone do WhatsApp de: {whatsapp_icon_path_abs}")
    icon_size = 0.2*inch

    if os.path.exists(whatsapp_icon_path_abs):
        try:
            whatsapp_icon = Image(whatsapp_icon_path_abs, width=icon_size, height=icon_size)
            whatsapp_icon_element = whatsapp_icon
            print("Ícone do WhatsApp carregado com sucesso!")
        except Exception as e:
            print(f"Erro ao carregar ícone do WhatsApp: {str(e)}")
            whatsapp_icon_element = Paragraph("<b>[!]</b>", styles['RightContact'])
    else:
        print(f"Arquivo do ícone do WhatsApp não encontrado em: {whatsapp_icon_path_abs}")
        whatsapp_icon_element = Paragraph("<b>[!]</b>", styles['RightContact'])

    # Elementos alinhados à direita
    right_aligned_elements = [
        Paragraph("<b>ORÇAMENTO</b>", styles['RightBold']),
        Spacer(1, 0.05*inch),
        Paragraph(f"Data: {dados_gerais['data']}", styles['RightNormal'])
    ]

    # Criar a tabela principal do cabeçalho
    header_main_data = [
        [logo_element, right_aligned_elements]
    ]
    header_main_table = Table(header_main_data, colWidths=col_widths_header_main)
    header_style = TableStyle([
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
    ])
    header_main_table.setStyle(header_style)
    elements.append(header_main_table)

    elements.append(Spacer(1, 0.2*inch))

    # --- Contato ---
    # Tabela para o contato centralizado com texto e ícone dentro da borda
    # Criar uma tabela para o texto e ícone do contato com borda
    contact_data = [
        [Paragraph("Para maiores informações entrar em contato com AIRTON - (48) 9 8427-2395 ", styles['ContactLarge']), whatsapp_icon_element]
    ]
    # Larguras: largura do texto e ícone combinados para 7.1 polegadas
    # Ajustar as larguras das colunas para distribuir o espaço adequadamente
    col_widths_contact = [6.8*inch, 0.3*inch] # Ajustar larguras
    contact_table = Table(contact_data, colWidths=col_widths_contact)
    contact_style = TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black), # Borda no texto e ícone
        ('ALIGN', (0, 0), (0, 0), 'RIGHT'), # Alinhar texto à direita na célula
        ('ALIGN', (1, 0), (1, 0), 'LEFT'),  # Alinhar ícone à esquerda na célula
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        # Alinhar a tabela inteira ao centro na página
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'), # Este alinhamento será aplicado à célula da tabela principal (implícita)
    ])
    contact_table.setStyle(contact_style)

    elements.append(contact_table)

    elements.append(Spacer(1, 0.2*inch))

    # --- Dados do Cliente ---
    # Criar tabelas com bordas para cliente e endereço
    cliente_data = [[Paragraph(f"<b>CLIENTE:</b> {dados_cliente['nome']}", styles['CenteredBold'])]] # Alterado para estilo CenteredBold para negrito total e centralização
    cliente_table = Table(cliente_data, colWidths=[7.1*inch])
    cliente_style = TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ])
    cliente_table.setStyle(cliente_style)
    elements.append(cliente_table)

    # Adicionar a seção de Tipo e Número de Documento com borda abaixo do nome do cliente
    documento_data = [[Paragraph(f"<b>{dados_cliente['documento_tipo']}:</b> {formatar_documento(dados_cliente['documento_tipo'], dados_cliente['documento_numero'])}", styles['CenteredBold'])]] # Formatar o número do documento
    documento_table = Table(documento_data, colWidths=[7.1*inch])
    documento_style = TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ])
    documento_table.setStyle(documento_style)
    elements.append(documento_table)

    # Remover Spacer entre cliente e endereço (agora entre documento e endereço)
    # elements.append(Spacer(1, 0.1*inch))

    endereco_data = [[Paragraph(f"<b>ENDEREÇO:</b> {dados_cliente['endereco']}", styles['CenteredBold'])]] # Alterado para estilo CenteredBold para negrito total e centralização
    endereco_table = Table(endereco_data, colWidths=[7.1*inch])
    endereco_style = TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ])
    endereco_table.setStyle(endereco_style)
    elements.append(endereco_table)
    elements.append(Spacer(1, 0.1*inch))

    # --- Adicionar Tabela de Itens ---
    # Cabeçalho da tabela de itens
    data = [
        [
            Paragraph("<b>Item</b>", styles['CenteredBold']),
            Paragraph("<b>Descrição</b>", styles['CenteredBold']), # Mudado para centralizado
            Paragraph("<b>Quantidade</b>", styles['CenteredBold']),
            Paragraph("<b>Preço Unitário (R$)</b>", styles['CenteredBold']),
            Paragraph("<b>Total (R$)</b>", styles['CenteredBold'])
        ]
    ]

    # Dados dos itens
    for item in itens:
        # Usar Paragraph para as descrições e alinhar
        descricao_principal = Paragraph(str(item.get('tipo_item', '')), styles['Centered'])
        descricao_adicional = item.get('descricao_adicional', '')

        # Lista para os elementos da descrição - descrição adicional (se houver) acima do tipo
        descricao_elements = []
        if descricao_adicional:
             descricao_elements.append(Paragraph(descricao_adicional, styles['Centered'])) # Descrição adicional acima
        descricao_elements.append(descricao_principal) # Tipo de item abaixo

        # Definir unidade de acordo com o tipo do item
        tipo_item = str(item.get('tipo_item', ''))
        if tipo_item in ["MALHA POP", "PEÇA EPS", "PONTO DE LUZ CONCRETO"]:
            unidade = ' un.'
        else:
            unidade = ' m²'

        data.append([
            Paragraph(str(item.get('item_numero', '')), styles['Centered']),
            descricao_elements, # Usar a lista de elementos para a descrição
            Paragraph(str(item.get('quantidade', '')) + unidade, styles['Centered']), # Unidade dinâmica
            Paragraph(f"R$ {float(str(item.get('preco_unitario', '0')).replace(',', '.')):.2f}".replace('.', ','), styles['Centered']), # Formatar Preço Unitário como R$
            Paragraph("R$ " + str(item.get('total', '')), styles['Centered']) # Adicionar R$ prefixo ao Total
        ])

    # Criar a tabela de itens
    col_widths_items = [0.5*inch, 2.8*inch, 1.2*inch, 1.3*inch, 1.3*inch]
    table = Table(data, colWidths=col_widths_items)

    # Estilo da tabela de itens - ajuste para corresponder ao seu PDF e centralizar conteúdo
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0F0F0')), # Fundo cinza claro para o cabeçalho
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black), # Texto preto no cabeçalho
        ('FONTNAME', (0, 0), (-1, 0), 'Roboto-Bold'), # Fonte negrito no cabeçalho
        ('FONTSIZE', (0, 0), (-1, 0), 10), # Tamanho da fonte do cabeçalho (um pouco maior que o corpo)
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8), # Espaçamento abaixo do cabeçalho
        ('TOPPADDING', (0, 0), (-1, -1), 6), # Aumentando o espaçamento interno superior
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6), # Aumentando o espaçamento interno inferior
        ('GRID', (0, 0), (-1, -1), 1, colors.black), # Grade
        ('BOX', (0, 0), (-1, -1), 1, colors.black), # Borda externa
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), # Alinhar verticalmente ao meio
        # Alinhamento horizontal das células
        ('ALIGN', (0, 0), (0, -1), 'CENTER'), # Coluna Item - Centro
        ('ALIGN', (1, 0), (1, -1), 'CENTER'), # Coluna Descrição - Centro (mudado)
        ('ALIGN', (2, 0), (2, -1), 'CENTER'), # Coluna Quantidade - Centro
        ('ALIGN', (3, 0), (3, -1), 'CENTER'), # Coluna Preço Unitário - Centro
        ('ALIGN', (4, 0), (4, -1), 'CENTER'), # Coluna Total - Centro
        # Aumentando o tamanho da fonte para o conteúdo da tabela
        ('FONTSIZE', (0, 1), (-1, -1), 9), # Tamanho da fonte para o conteúdo (fonte base)
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#FAFAFA')), # Fundo cinza muito claro para as linhas de dados
        ('BACKGROUND', (0, 2), (-1, -1), colors.HexColor('#FFFFFF')), # Fundo branco para as linhas de dados (alternado)
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAFAFA'), colors.HexColor('#FFFFFF')]), # Estilo para listras alternadas
    ])
    table.setStyle(style)
    elements.append(table)

    elements.append(Spacer(1, 0.2*inch)) # Espaço após a tabela

    # --- Total Geral ---
    # Posicionar o total geral à direita usando uma tabela com bordas
    tipo_desconto = combo_tipo_desconto.get()
    valor_desconto = entry_desconto.get().strip()
    
    if not valor_desconto:  # Se o campo estiver vazio
        texto_desconto = "0%"
    else:
        if tipo_desconto == "Porcentagem (%)":
            texto_desconto = f"{valor_desconto}%"
        else:
            texto_desconto = f"R$ {float(valor_desconto.replace(',', '.')):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    
    total_data = [
        [Paragraph("<b>DESCONTO:</b>", styles['RightBold']),
         Paragraph(texto_desconto, styles['RedBold'])],  # Mudado para RedBold para igualar ao total
        [Paragraph("<b>TOTAL GERAL:</b>", styles['RightBold']),
         Paragraph(dados_gerais['total_geral'], styles['RedBold'])]
    ]
    col_widths_total = [5.6*inch, 1.5*inch] # Manter larguras existentes
    total_table = Table(total_data, colWidths=col_widths_total) # Usar larguras definidas
    total_table_style = TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black), # Borda ao redor
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6), # Ajustar padding
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black), # Linha separando desconto do total
    ])
    total_table.setStyle(total_table_style)
    elements.append(total_table)

    elements.append(Spacer(1, 0.3*inch))

    # --- Informações de Entrega e Pagamento ---
    # Criar uma tabela para as informações finais com bordas
    info_data = [
        [Paragraph(f"<b>ENTREGA SERÁ EFETUADA EM ATÉ {dados_gerais['prazo_entrega']} DIAS APÓS PAGAMENTO.</b>", styles['InfoSection'])], # Usar novo estilo
        [Paragraph(f"<b>FORMA DE PAGAMENTO:</b> {dados_gerais['forma_pagamento']}", styles['InfoSection'])], # Usar novo estilo
        [Paragraph(f"<b>DADOS PARA PAGAMENTO:</b><br/>{dados_gerais['dados_pagamento'].replace('\n', '<br/>')}", styles['InfoSection'])] # Usar novo estilo
    ]

    # Criar a tabela com largura total disponível
    info_table = Table(info_data, colWidths=[7.1*inch])
    
    # Estilo da tabela com bordas e espaçamento
    info_style = TableStyle([
        # Bordas externas
        ('BOX', (0, 0), (-1, -1), 0.5, colors.black), # Diminuir espessura da borda
        # Linhas horizontais entre as seções
        ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.black), # Diminuir espessura da linha
        ('LINEBELOW', (0, 1), (-1, 1), 0.5, colors.black), # Diminuir espessura da linha
        # Espaçamento interno
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 20),
        ('RIGHTPADDING', (0, 0), (-1, -1), 20),
        # Alinhamento
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        # Fundo da primeira linha (Entrega)
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F8F8F8')),
        # Fundo da segunda linha (Forma de Pagamento)
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#F0F0F0')),
        # Fundo da terceira linha (Dados para Pagamento)
        ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#F8F8F8')),
    ])
    info_table.setStyle(info_style)
    elements.append(info_table)

    # Adicionar o rodapé à construção do documento
    # doc.build(elements, onFirstPage=footer, onLaterPages=footer)

    print("Tentando construir o PDF...")
    # Remover a linha original de construção do PDF
    # try:
    #     doc.build(elements)
    #     print("PDF construído com sucesso.")
    #     messagebox.showinfo("Sucesso", f"Orçamento gerado com sucesso em: {filepath}")
    # except Exception as e:
    #     print(f"Erro ao construir o PDF: {e}")
    #     messagebox.showerror("Erro ao Gerar PDF", f"Ocorreu um erro ao construir o PDF: {e}")

    # Construir o PDF com o rodapé e tratamento de erro
    try:
        doc.build(elements, onFirstPage=footer, onLaterPages=footer) # Incluir o rodapé aqui
        print("PDF construído com sucesso.")
        messagebox.showinfo("Sucesso", f"Orçamento gerado com sucesso em: {filepath}")
    except Exception as e:
        print(f"Erro ao construir o PDF: {e}")
        messagebox.showerror("Erro ao Gerar PDF", f"Ocorreu um erro ao construir o PDF: {e}")

# Função que será chamada ao clicar no botão de gerar PDF
def gerar_orcamento_pdf():
    print("Botão 'Gerar Orçamento PDF' clicado.")
    if not itens_orcamento:
        print("Lista de itens vazia. Exibindo aviso.")
        messagebox.showwarning("Lista Vazia", "Por favor, adicione itens ao orçamento antes de gerar o PDF.")
        return

    # Coletar os dados da interface
    dados_cliente = {
        "nome": entry_cliente_nome.get(),
        "endereco": entry_cliente_endereco.get(),
        "documento_tipo": combo_documento_tipo.get(),
        "documento_numero": entry_documento_numero.get(),
    }
    dados_gerais = {
        "data": entry_data.get(),
        "prazo_entrega": entry_prazo_entrega.get(),
        "forma_pagamento": entry_forma_pagamento.get(),
        "dados_pagamento": entry_dados_pagamento.get(),
        "total_geral": label_total_geral_valor.cget("text") # Pegar o total formatado
    }
    # A lista de itens já está em 'itens_orcamento'

    print("Abrindo diálogo para salvar arquivo...")
    # Abrir diálogo para salvar o arquivo
    file_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("Arquivos PDF", "*.pdf")],
                                            initialfile=f"Orçamento_{dados_cliente['nome'].replace(' ', '_')}_{date.today().strftime('%Y%m%d')}.pdf")

    print(f"Caminho do arquivo selecionado: {file_path}")

    # Verificar se o usuário selecionou um local para salvar (file_path será uma string não vazia se sim)
    if file_path:
        print("Caminho do arquivo válido. Chamando gerar_pdf_com_reportlab...")
        gerar_pdf_com_reportlab(dados_cliente, dados_gerais, itens_orcamento, file_path)
    else:
        print("Nenhum caminho de arquivo selecionado (diálogo cancelado?).")


# --- Configuração da Janela Principal ---
root = tk.Tk()
root.title("Gerador de Orçamentos ACJ LAJES")

# Tentar definir o ícone da janela
logo_icon_relative_path = "logo.png" # Caminho relativo da logo para o ícone da janela (apenas o nome do arquivo)
logo_icon_path_abs = resource_path(logo_icon_relative_path) # Obter caminho absoluto em ambiente PyInstaller
try:
    # Abrir a imagem usando Pillow
    pil_image = PIL_Image.open(logo_icon_path_abs)
    # Converter para formato compatível com Tkinter
    tk_image = ImageTk.PhotoImage(pil_image)
    # Definir como ícone da janela
    root.iconphoto(False, tk_image)
    print(f"Ícone da janela definido com sucesso a partir de '{logo_icon_path_abs}'.")
except FileNotFoundError:
    print(f"Erro: Arquivo de ícone não encontrado em '{logo_icon_path_abs}'. Certifique-se de que o caminho está correto.")
except Exception as e:
    print(f"Erro ao definir o ícone da janela: {e}")

# --- Frame para Dados do Cliente ---
frame_cliente = ttk.LabelFrame(root, text="Dados do Cliente")
frame_cliente.grid(row=0, column=0, padx=10, pady=5, sticky="ew")

# Reposicionando campos:
# Nome do Cliente agora está na primeira linha
label_cliente_nome = ttk.Label(frame_cliente, text="Nome:")
label_cliente_nome.grid(row=0, column=0, padx=5, pady=2, sticky="w")
entry_cliente_nome = ttk.Entry(frame_cliente, width=50)
entry_cliente_nome.grid(row=0, column=1, padx=5, pady=2, sticky="ew")

# Tipo e Número de Documento agora estão na segunda e terceira linhas
label_documento_tipo = ttk.Label(frame_cliente, text="Tipo de Documento:")
label_documento_tipo.grid(row=1, column=0, padx=5, pady=2, sticky="w")
opcoes_documento = ["CPF", "CNPJ"]
combo_documento_tipo = ttk.Combobox(frame_cliente, values=opcoes_documento, state="readonly")
combo_documento_tipo.grid(row=1, column=1, padx=5, pady=2, sticky="ew")
combo_documento_tipo.set(opcoes_documento[0]) # Selecionar CPF por padrão

label_documento_numero = ttk.Label(frame_cliente, text="Documento:")
label_documento_numero.grid(row=2, column=0, padx=5, pady=2, sticky="w")
entry_documento_numero = ttk.Entry(frame_cliente, width=50)
entry_documento_numero.grid(row=2, column=1, padx=5, pady=2, sticky="ew")

label_cliente_endereco = ttk.Label(frame_cliente, text="Endereço:")
label_cliente_endereco.grid(row=3, column=0, padx=5, pady=2, sticky="w")
entry_cliente_endereco = ttk.Entry(frame_cliente, width=50)
entry_cliente_endereco.grid(row=3, column=1, padx=5, pady=2, sticky="ew")

# Configurar expansão dentro do frame_cliente
frame_cliente.columnconfigure(1, weight=1)

# --- Frame para Informações Gerais ---
frame_gerais = ttk.LabelFrame(root, text="Informações Gerais")
frame_gerais.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

label_data = ttk.Label(frame_gerais, text="Data:")
label_data.grid(row=0, column=0, padx=5, pady=2, sticky="w")
entry_data = ttk.Entry(frame_gerais, width=20)
entry_data.grid(row=0, column=1, padx=5, pady=2, sticky="w")
# Preencher a data atual por padrão
entry_data.insert(0, date.today().strftime("%d/%m/%Y"))

label_prazo_entrega = ttk.Label(frame_gerais, text="Prazo de Entrega (dias):")
label_prazo_entrega.grid(row=1, column=0, padx=5, pady=2, sticky="w")
entry_prazo_entrega = ttk.Entry(frame_gerais, width=10)
entry_prazo_entrega.grid(row=1, column=1, padx=5, pady=2, sticky="w")
entry_prazo_entrega.insert(0, "7") # Preencher com valor padrão de 7 dias

label_forma_pagamento = ttk.Label(frame_gerais, text="Forma de Pagamento:")
label_forma_pagamento.grid(row=2, column=0, padx=5, pady=2, sticky="w")
entry_forma_pagamento = ttk.Entry(frame_gerais, width=50)
entry_forma_pagamento.grid(row=2, column=1, padx=5, pady=2, sticky="ew")
entry_forma_pagamento.insert(0, "PIX OU DINHEIRO") # Preencher com texto padrão

label_dados_pagamento = ttk.Label(frame_gerais, text="Dados para Pagamento:")
label_dados_pagamento.grid(row=3, column=0, padx=5, pady=2, sticky="w")
entry_dados_pagamento = ttk.Entry(frame_gerais, width=50)
entry_dados_pagamento.grid(row=3, column=1, padx=5, pady=2, sticky="ew")
entry_dados_pagamento.insert(0, "CHAVE PIX CNPJ - 00970.886/0001-04 - ACJ LAJES TRELIÇADAS OU AIRTON PEDROTTI ME") # Preencher com texto padrão

# Adicionar campo de desconto
label_desconto = ttk.Label(frame_gerais, text="Desconto:")
label_desconto.grid(row=4, column=0, padx=5, pady=2, sticky="w")

# Frame para agrupar os campos de desconto
frame_desconto = ttk.Frame(frame_gerais)
frame_desconto.grid(row=4, column=1, padx=5, pady=2, sticky="w")

# Combobox para tipo de desconto
combo_tipo_desconto = ttk.Combobox(frame_desconto, values=["Porcentagem (%)", "Valor Fixo (R$)"], state="readonly", width=15)
combo_tipo_desconto.grid(row=0, column=0, padx=(0, 5))
combo_tipo_desconto.set("Porcentagem (%)")

# Campo de entrada do desconto
entry_desconto = ttk.Entry(frame_desconto, width=10)
entry_desconto.grid(row=0, column=1)

# Função para validar e atualizar o desconto
def validar_desconto(event=None):
    try:
        valor = entry_desconto.get().strip()
        if not valor:  # Se o campo estiver vazio
            calcular_total_geral()
            return
            
        valor = valor.replace(',', '.')
        desconto = float(valor)
        tipo_desconto = combo_tipo_desconto.get()
        
        if tipo_desconto == "Porcentagem (%)":
            if desconto < 0:
                entry_desconto.delete(0, tk.END)
            elif desconto > 100:
                entry_desconto.delete(0, tk.END)
                entry_desconto.insert(0, "100")
        else:  # Valor Fixo (R$)
            if desconto < 0:
                entry_desconto.delete(0, tk.END)
        
        calcular_total_geral()
    except ValueError:
        entry_desconto.delete(0, tk.END)
        calcular_total_geral()

# Vincular a função de validação ao campo de desconto e ao combobox
entry_desconto.bind('<KeyRelease>', validar_desconto)
entry_desconto.bind('<FocusOut>', validar_desconto)
combo_tipo_desconto.bind('<<ComboboxSelected>>', validar_desconto)

# Configurar expansão dentro do frame_gerais
frame_gerais.columnconfigure(1, weight=1) # Coluna dos campos de texto longos


# --- Frame para Adicionar Itens ---
frame_adicionar_item = ttk.LabelFrame(root, text="Adicionar Item")
frame_adicionar_item.grid(row=2, column=0, padx=10, pady=5, sticky="ew")

# Opções dos itens conforme fornecido pelo usuário
opcoes_itens = [
    "LAJE TRELIÇADA H8 COM CERÂMICA",
    "LAJE TRELIÇADA H8 COM EPS",
    "LAJE TRELIÇADA H12 COM CERÂMICA",
    "LAJE TRELIÇADA H12 COM EPS",
    "LAJE TRELIÇADA H16 COM CERÂMICA",
    "LAJE TRELIÇADA H16 COM EPS",
    "LAJE TRELIÇADA H30 COM CERÂMICA",
    "LAJE TRELIÇADA H30 COM EPS",
    "PONTO DE LUZ CONCRETO",
    "MALHA POP",
    "PEÇA EPS",
]

label_tipo_item = ttk.Label(frame_adicionar_item, text="Tipo:")
label_tipo_item.grid(row=0, column=0, padx=5, pady=2, sticky="w")
# state="normal" permite escolher da lista OU digitar um produto novo
combo_tipo_item = ttk.Combobox(frame_adicionar_item, values=opcoes_itens, state="normal")
combo_tipo_item.grid(row=0, column=1, padx=5, pady=2, sticky="ew")
combo_tipo_item.set(opcoes_itens[0] if opcoes_itens else '') # Selecionar o primeiro item por padrão

label_item_descricao_adicional = ttk.Label(frame_adicionar_item, text="Descrição Adicional:")
label_item_descricao_adicional.grid(row=1, column=0, padx=5, pady=2, sticky="w")
entry_item_descricao_adicional = ttk.Entry(frame_adicionar_item, width=50)
entry_item_descricao_adicional.grid(row=1, column=1, padx=5, pady=2, sticky="ew")

label_item_quantidade = ttk.Label(frame_adicionar_item, text="Quantidade:")
label_item_quantidade.grid(row=0, column=2, padx=5, pady=2, sticky="w")
entry_item_quantidade = ttk.Entry(frame_adicionar_item, width=15) # Aumentei um pouco a largura
entry_item_quantidade.grid(row=0, column=3, padx=5, pady=2, sticky="ew")

label_item_preco_unitario = ttk.Label(frame_adicionar_item, text="Preço Unitário:")
label_item_preco_unitario.grid(row=1, column=2, padx=5, pady=2, sticky="w")
entry_item_preco_unitario = ttk.Entry(frame_adicionar_item, width=15) # Aumentei um pouco a largura
entry_item_preco_unitario.grid(row=1, column=3, padx=5, pady=2, sticky="ew")

# Botões de Ação para Itens
frame_botoes_item = ttk.Frame(frame_adicionar_item)
frame_botoes_item.grid(row=2, column=0, columnspan=4, padx=5, pady=5, sticky="ew")

btn_adicionar_item = ttk.Button(frame_botoes_item, text="Adicionar Item", command=adicionar_item)
btn_adicionar_item.pack(side=tk.LEFT, expand=True, fill="x", padx=2)

btn_remover_item = ttk.Button(frame_botoes_item, text="Remover Item Selecionado", command=remover_item)
btn_remover_item.pack(side=tk.LEFT, expand=True, fill="x", padx=2)


# Configurar expansão dentro do frame_adicionar_item
frame_adicionar_item.columnconfigure(1, weight=1) # Coluna da descrição adicional
frame_adicionar_item.columnconfigure(3, weight=1) # Coluna do preço unitário
frame_botoes_item.columnconfigure(0, weight=1) # Botão adicionar expande
frame_botoes_item.columnconfigure(1, weight=1) # Botão remover expande


# --- Frame para Itens Adicionados (Treeview) ---
frame_itens_adicionados = ttk.LabelFrame(root, text="Itens Adicionados")
frame_itens_adicionados.grid(row=3, column=0, padx=10, pady=5, sticky="ew")

# Treeview para exibir os itens
tree_itens = ttk.Treeview(frame_itens_adicionados, columns=("Item", "Descrição", "Quantidade", "Preço Unitário", "Total"), show="headings")
tree_itens.heading("Item", text="Item", anchor=tk.CENTER)
tree_itens.heading("Descrição", text="Descrição", anchor=tk.W)
tree_itens.heading("Quantidade", text="Quantidade", anchor=tk.CENTER)
tree_itens.heading("Preço Unitário", text="Preço Unitário", anchor=tk.CENTER)
tree_itens.heading("Total", text="Total", anchor=tk.CENTER)

# Definir larguras das colunas (ajuste conforme necessário)
# tree_itens.column("#0", width=0, stretch=tk.NO) # Ocultar a primeira coluna vazia do iid
tree_itens.column("Item", width=50, anchor=tk.CENTER)
tree_itens.column("Descrição", width=300, anchor=tk.W)
tree_itens.column("Quantidade", width=100, anchor=tk.CENTER)
tree_itens.column("Preço Unitário", width=100, anchor=tk.CENTER)
tree_itens.column("Total", width=100, anchor=tk.CENTER)


tree_itens.pack(pady=5, fill="both", expand=True)

# --- Total Geral ---
frame_total_geral = ttk.Frame(root)
frame_total_geral.grid(row=4, column=0, padx=10, pady=5, sticky="ew")

label_total_geral_texto = ttk.Label(frame_total_geral, text="TOTAL GERAL:", font=('TkDefaultFont', 10, 'bold'))
label_total_geral_texto.pack(side=tk.LEFT, padx=5)

label_total_geral_valor = ttk.Label(frame_total_geral, text="R$ 0,00", font=('TkDefaultFont', 10, 'bold'))
label_total_geral_valor.pack(side=tk.RIGHT, padx=5)


# --- Botão para Gerar PDF ---
btn_gerar_pdf = ttk.Button(root, text="Gerar Orçamento PDF", command=gerar_orcamento_pdf)
btn_gerar_pdf.grid(row=5, column=0, padx=10, pady=10)

# Configurar expansão das colunas e linhas da janela principal
root.columnconfigure(0, weight=1)
root.rowconfigure(3, weight=1) # A Treeview deve expandir


# --- Iniciar a Aplicação ---
root.mainloop()
