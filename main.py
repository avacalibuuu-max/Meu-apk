# Geloterm App - versão sem Preview PDF, com Garantia/Observações, Busca flexível
# e "Consultar Cliente" movido para o botão "Clientes" do menu inicial.
# Data: 2025-08-15

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard

import os
import re
import unicodedata
import datetime
import webbrowser
from urllib.parse import quote

# --- PDF (reportlab) ---
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    REPORTLAB_OK = True
except Exception:
    REPORTLAB_OK = False

# --- Caminhos Android ---
from jnius import autoclass
Environment = autoclass('android.os.Environment')
downloads_path = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS).getAbsolutePath()

LOG_PATH = "/storage/emulated/0/empresa/log/logs_clientes.txt"
PDF_DIR  = "/storage/emulated/0/empresa/nota"
TEMP_PREVIEW = os.path.join(downloads_path, "temp_preview.pdf")  # Preview agora em Downloads

# Criar pastas necessárias
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
os.makedirs(PDF_DIR, exist_ok=True)


def show_popup(title, message, on_ok=None):
    content = BoxLayout(orientation="vertical", padding=10, spacing=10)
    content.add_widget(Label(text=message))
    btn = Button(text="OK", size_hint=(1, 0.4))
    content.add_widget(btn)
    popup = Popup(title=title, content=content, size_hint=(0.9, 0.4))
    if on_ok:
        btn.bind(on_release=lambda *a: (popup.dismiss(), on_ok()))
    else:
        btn.bind(on_release=popup.dismiss)
    popup.open()


def sanitize_filename(name: str) -> str:
    nfkd = unicodedata.normalize("NFKD", name)
    no_accents = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    cleaned = "".join(ch if (ch.isalnum() or ch in (" ", "_", "-")) else "_" for ch in no_accents)
    cleaned = re.sub(r"\s+", "_", cleaned).strip("_")
    return cleaned or "cliente"


def next_pdf_path(base: str, folder: str) -> str:
    os.makedirs(folder, exist_ok=True)
    pattern = re.compile(rf"^{re.escape(base)}_(\d+)\.pdf$", re.IGNORECASE)
    max_n = 0
    try:
        for fname in os.listdir(folder):
            m = pattern.match(fname)
            if m:
                n = int(m.group(1))
                if n > max_n:
                    max_n = n
    except Exception:
        max_n = 0
    return os.path.join(folder, f"{base}_{max_n + 1}.pdf")


# ===================== Telas =====================

class TelaInicial(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Window.clearcolor = (0, 0.4, 0.8, 1)

        layout = BoxLayout(orientation="vertical", padding=20, spacing=20)
        layout.add_widget(Label(text="41 9 9805-5975", font_size=14, size_hint=(1, 0.1)))
        layout.add_widget(Label(text="Geloterm Refrigeração", font_size=32, bold=True, size_hint=(1, 0.4)))

        btn_tecnico = Button(text="Técnicos", font_size=24, size_hint=(1, 0.15))
        btn_tecnico.bind(on_press=lambda x: setattr(self.manager, 'current', 'login_tecnico'))
        layout.add_widget(btn_tecnico)

        # Botão Clientes agora abre consulta diretamente
        btn_cliente = Button(text="Clientes", font_size=24, size_hint=(1, 0.15))
        btn_cliente.bind(on_press=lambda x: setattr(self.manager, 'current', 'consulta'))
        layout.add_widget(btn_cliente)

        layout.add_widget(Label(text="© Copyright Geloterm", font_size=12, size_hint=(1, 0.1)))
        self.add_widget(layout)


class LoginTecnico(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation="vertical", padding=20, spacing=20)

        layout.add_widget(Label(text="Senha de Técnico:", font_size=20))
        self.senha_input = TextInput(password=True, multiline=False, font_size=20)
        layout.add_widget(self.senha_input)

        btn_login = Button(text="Entrar", font_size=20)
        btn_login.bind(on_press=self.verificar_senha)
        layout.add_widget(btn_login)

        btn_voltar = Button(text="Voltar", font_size=18)
        btn_voltar.bind(on_press=lambda x: setattr(self.manager, 'current', 'inicial'))
        layout.add_widget(btn_voltar)

        self.add_widget(layout)

    def verificar_senha(self, instance):
        if self.senha_input.text == "b.boys123":
            self.manager.current = "tecnico"
        else:
            self.senha_input.text = ""
            self.senha_input.hint_text = "Senha incorreta!"


class PainelTecnico(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Limpa preview antigo
        try:
            if os.path.exists(TEMP_PREVIEW):
                os.remove(TEMP_PREVIEW)
        except Exception as e:
            print(f"Erro ao excluir preview antigo: {e}")

        scroll = ScrollView(size_hint=(1, 1))
        grid = GridLayout(cols=2, padding=20, spacing=10, size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        field_h = 50

        self.nome = TextInput(hint_text="Nome do Cliente", size_hint_y=None, height=field_h)
        grid.add_widget(self.nome)
        self.endereco = TextInput(hint_text="Endereço", size_hint_y=None, height=field_h)
        grid.add_widget(self.endereco)
        self.telefone = TextInput(hint_text="Telefone (somente números)", size_hint_y=None, height=field_h)
        grid.add_widget(self.telefone)
        self.empresa = TextInput(hint_text="Empresa", size_hint_y=None, height=field_h)
        grid.add_widget(self.empresa)
        self.servico = TextInput(hint_text="Serviço Realizado", size_hint_y=None, height=field_h)
        grid.add_widget(self.servico)
        self.valor = TextInput(hint_text="Valor", size_hint_y=None, height=field_h)
        grid.add_widget(self.valor)

        # Campos novos
        self.garantia = TextInput(hint_text="Garantia (ex: 90 dias)", size_hint_y=None, height=field_h)
        grid.add_widget(self.garantia)
        self.observacao = TextInput(hint_text="Observações", multiline=True, size_hint_y=None, height=field_h*2)
        grid.add_widget(self.observacao)

        self.data_servico = TextInput(text=datetime.datetime.now().strftime('%d/%m/%Y'),
                                      hint_text="Data do Serviço",
                                      size_hint_y=None, height=field_h)
        grid.add_widget(Label(text=""))
        grid.add_widget(self.data_servico)

        # Botões (Preview removido)
        btn_salvar = Button(text="Salvar PDF + WhatsApp", size_hint_y=None, height=field_h)
        btn_salvar.bind(on_press=self.gerar_pdf_final)
        grid.add_widget(btn_salvar)

        btn_voltar = Button(text="Voltar", size_hint_y=None, height=field_h)
        btn_voltar.bind(on_press=lambda x: setattr(self.manager, 'current', 'inicial'))
        grid.add_widget(btn_voltar)
        grid.add_widget(Label(text=""))

        scroll.add_widget(grid)
        self.add_widget(scroll)

    def gerar_pdf(self, caminho):
        if not REPORTLAB_OK:
            show_popup("Falta o módulo PDF", "Instale: pip install reportlab --no-cache-dir")
            return

        c = canvas.Canvas(caminho, pagesize=A4)
        largura, altura = A4

        # Cabeçalho
        c.setFont("Helvetica-Bold", 18)
        c.drawCentredString(largura/2, altura - 30, "Geloterm Refrigeração")
        c.setFont("Helvetica", 12)
        c.drawCentredString(largura/2, altura - 50, "Nota de Serviço")
        c.setStrokeColor(colors.black)
        c.setLineWidth(1)
        c.line(20, altura - 60, largura - 20, altura - 60)

        # Corpo
        y = altura - 90
        campos = [
            ("Data", self.data_servico.text),
            ("Cliente", self.nome.text),
            ("Endereço", self.endereco.text),
            ("Telefone", self.telefone.text),
            ("Empresa", self.empresa.text),
            ("Serviço Realizado", self.servico.text),
            ("Valor", f"R$ {self.valor.text}"),
            ("Garantia", self.garantia.text),
            ("Observações", self.observacao.text)
        ]
        c.setFont("Helvetica", 12)
        for label, valor in campos:
            c.drawString(30, y, f"{label}: {valor}")
            y -= 20
            c.setStrokeColor(colors.lightgrey)
            c.setLineWidth(0.3)
            c.line(20, y+5, largura - 20, y+5)

        y -= 15
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(30, y, "Trechos do Código de Defesa do Consumidor:")
        y -= 15
        c.setFont("Helvetica", 9)
        texto_cdc = [
            "Art. 6º - São direitos básicos do consumidor a proteção da vida, saúde e segurança.",
            "Art. 18 - Fornecedores respondem solidariamente pelos vícios de qualidade."
        ]
        for linha in texto_cdc:
            c.drawString(35, y, linha)
            y -= 12

        y -= 20
        c.setFont("Helvetica-Bold", 12)
        c.drawCentredString(largura/2, y, "Volte sempre! Obrigado pela preferência.")
        c.showPage()
        c.save()

    def gerar_pdf_final(self, instance):
        base = sanitize_filename(self.nome.text)
        caminho_pdf = next_pdf_path(base, PDF_DIR)
        self.gerar_pdf(caminho_pdf)

        try:
            if os.path.exists(TEMP_PREVIEW):
                os.remove(TEMP_PREVIEW)
        except Exception as e:
            print(f"Erro ao excluir PDF temporário: {e}")

        try:
            os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
            dados = f"{self.data_servico.text} | {self.nome.text} | {self.telefone.text} | {self.servico.text} | {self.valor.text} | {self.garantia.text} | {self.observacao.text}\n"
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(dados)
        except Exception as e:
            show_popup("Atenção (log)", f"Não foi possível escrever o log.\n{e}")

        show_popup("PDF gerado", f"Arquivo salvo como:\n{caminho_pdf}", on_ok=self.enviar_whatsapp)

    def enviar_whatsapp(self):
        try:
            numero = "".join(ch for ch in self.telefone.text if ch.isdigit())
            if not numero:
                show_popup("Número inválido", "Informe o telefone do cliente (apenas números).")
                return
            if not numero.startswith("55"):
                numero = "55" + numero
            mensagem = f"Olá {self.nome.text}, segue a nota do serviço realizado no dia {self.data_servico.text}."
            url_app = f"whatsapp://send?phone={numero}&text={quote(mensagem)}"
            if not webbrowser.open(url_app):
                webbrowser.open(f"https://wa.me/{numero}?text={quote(mensagem)}")
        except Exception as e:
            show_popup("Erro ao abrir WhatsApp", str(e))


class ConsultarCliente(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation="vertical", padding=20, spacing=10)

        self.nome_input = TextInput(hint_text="Nome do Cliente")
        layout.add_widget(self.nome_input)
        self.telefone_input = TextInput(hint_text="Telefone")
        layout.add_widget(self.telefone_input)
        self.data_input = TextInput(hint_text="Data (dd/mm/aaaa)")
        layout.add_widget(self.data_input)

        btn_buscar = Button(text="Buscar")
        btn_buscar.bind(on_press=self.buscar_cliente)
        layout.add_widget(btn_buscar)

        # Label só para mensagens rápidas
        self.resultado = Label(text="", halign="left", valign="top")
        layout.add_widget(self.resultado)

        btn_voltar = Button(text="Voltar")
        btn_voltar.bind(on_press=lambda x: setattr(self.manager, 'current', 'inicial'))
        layout.add_widget(btn_voltar)

        self.add_widget(layout)

    def buscar_cliente(self, instance):
        if not os.path.exists(LOG_PATH):
            self.resultado.text = "Nenhum log encontrado."
            return
        try:
            with open(LOG_PATH, "r", encoding="utf-8") as f:
                linhas = f.readlines()
        except Exception as e:
            self.resultado.text = f"Erro lendo o log: {e}"
            return

        resultados = []
        for linha in linhas:
            if (not self.nome_input.text or self.nome_input.text.lower() in linha.lower()) and \
               (not self.telefone_input.text or self.telefone_input.text in linha) and \
               (not self.data_input.text or self.data_input.text in linha):
                resultados.append(linha.strip())

        if resultados:
            texto_resultado = "\n".join(resultados)

            # Label sem limite de tamanho para permitir scroll nas duas direções
            lbl = Label(
                text=texto_resultado,
                halign="left",
                valign="top",
                size_hint=(None, None)
            )
            # Faz o label crescer até o tamanho do texto (sem wrap)
            lbl.bind(texture_size=lbl.setter("size"))

            # ScrollView com rolagem horizontal e vertical
            scroll = ScrollView(size_hint=(1, 1), do_scroll_x=True, do_scroll_y=True)
            scroll.add_widget(lbl)

            # Botões no rodapé do popup
            botoes_box = BoxLayout(size_hint=(1, 0.15), spacing=10)
            btn_copiar = Button(text="Copiar")
            btn_fechar = Button(text="Fechar")
            botoes_box.add_widget(btn_copiar)
            botoes_box.add_widget(btn_fechar)

            # Ação de copiar com confirmação
            def copiar_texto(_btn):
                Clipboard.copy(texto_resultado)
                show_popup("Copiado", "Texto copiado com sucesso!")

            btn_copiar.bind(on_release=copiar_texto)

            conteudo = BoxLayout(orientation="vertical")
            conteudo.add_widget(scroll)
            conteudo.add_widget(botoes_box)

            popup = Popup(title="Resultados da Busca", content=conteudo, size_hint=(0.9, 0.9))
            btn_fechar.bind(on_release=popup.dismiss)
            popup.open()
        else:
            show_popup("Resultados", "Nenhum registro encontrado.")


class PainelCliente(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation="vertical", padding=20, spacing=20)
        layout.add_widget(Label(text="Painel Cliente (em desenvolvimento)", font_size=18))
        btn_voltar = Button(text="Voltar")
        btn_voltar.bind(on_press=lambda x: setattr(self.manager, 'current', 'inicial'))
        layout.add_widget(btn_voltar)
        self.add_widget(layout)


class Gerenciador(ScreenManager):
    pass


class MeuApp(App):
    def build(self):
        sm = Gerenciador()
        sm.add_widget(TelaInicial(name="inicial"))
        sm.add_widget(LoginTecnico(name="login_tecnico"))
        sm.add_widget(PainelTecnico(name="tecnico"))
        sm.add_widget(ConsultarCliente(name="consulta"))
        sm.add_widget(PainelCliente(name="cliente"))
        return sm


if __name__ == "__main__":
    MeuApp().run()