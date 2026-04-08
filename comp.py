import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import scipy.stats as stats
import os
import webbrowser
from itertools import combinations

# ==========================================
# MODEL: Lógica de Dados e Regras de Negócio
# ==========================================
class EstatisticaModel:
    def __init__(self):
        self.df = None
        self.resultados = {}
        self.variaveis_disponiveis = []

    def carregar_dados(self, caminho_arquivo):
        try:
            # Lê o Excel
            self.df = pd.read_excel(caminho_arquivo)
            
            # Tratamento de decimais: converte vírgula para ponto se lido como string
            for col in self.df.columns:
                if self.df[col].dtype == 'object':
                    try:
                        self.df[col] = self.df[col].astype(str).str.replace(',', '.').astype(float)
                    except ValueError:
                        pass # Mantém como está se não for possível converter (ex: strings reais)
            
            # Filtra apenas colunas numéricas, ignorando a coluna 'Time' ou 'Tempo'
            colunas_numericas = self.df.select_dtypes(include=['float64', 'int64']).columns
            self.variaveis_disponiveis = [col for col in colunas_numericas if col.lower() not in ['time', 'tempo']]
            return True
        except Exception as e:
            raise Exception(f"Erro ao ler o arquivo: {str(e)}")

    def executar_analise(self, variaveis_selecionadas):
        if len(variaveis_selecionadas) < 2:
            raise ValueError("Selecione pelo menos duas variáveis para comparação.")

        self.resultados.clear()
        
        # 1. Estatísticas Descritivas
        desc = self.df[variaveis_selecionadas].describe().T
        desc = desc[['mean', '50%', 'std', 'min', 'max']]
        desc.columns = ['Média', 'Mediana', 'Desvio Padrão', 'Mínimo', 'Máximo']
        self.resultados['Descritiva'] = desc

        grupos = [self.df[col].dropna().values for col in variaveis_selecionadas]

        # 2. Teste de Normalidade Individual (Shapiro-Wilk)
        shapiro_results = []
        normalidade_met = True
        for col, data in zip(variaveis_selecionadas, grupos):
            stat, p = stats.shapiro(data)
            is_normal = p > 0.05
            if not is_normal: normalidade_met = False
            shapiro_results.append({'Variável': col, 'Estatística W': stat, 'p-valor': p, 'Normal?': 'Sim' if is_normal else 'Não'})
        self.resultados['Normalidade'] = pd.DataFrame(shapiro_results)

        # 3. Teste de Homocedasticidade Geral (Levene Geral)
        stat_lev, p_lev = stats.levene(*grupos)
        homocedasticidade_met = p_lev > 0.05
        self.resultados['Homocedasticidade'] = pd.DataFrame([{
            'Estatística W': stat_lev, 
            'p-valor': p_lev, 
            'Variâncias Iguais? (Geral)': 'Sim' if homocedasticidade_met else 'Não'
        }])

        # 4. Testes Comparativos Gerais (ANOVA / Kruskal-Wallis)
        # ANOVA
        stat_anova, p_anova = stats.f_oneway(*grupos)
        self.resultados['ANOVA'] = pd.DataFrame([{'Estatística F': stat_anova, 'p-valor': p_anova}])

        # Kruskal-Wallis
        stat_kruskal, p_kruskal = stats.kruskal(*grupos)
        self.resultados['Kruskal-Wallis'] = pd.DataFrame([{'Estatística H': stat_kruskal, 'p-valor': p_kruskal}])

        # 5. Análise Post-Hoc (Comparações Múltiplas Pareadas individuais)
        pares = list(combinations(variaveis_selecionadas, 2))
        num_comparacoes = len(pares)
        
        posthoc_results = []
        for var1, var2 in pares:
            data1 = self.df[var1].dropna().values
            data2 = self.df[var2].dropna().values
            
            # Levene Pareado (Descobre quais pares específicos são homogêneos)
            stat_lev_pair, p_lev_pair = stats.levene(data1, data2)
            
            # T-Test Independente (Paramétrico) com Correção de Bonferroni
            stat_t, p_t = stats.ttest_ind(data1, data2)
            p_t_adj = min(p_t * num_comparacoes, 1.0) # Limita o teto do p-valor em 1.0
            
            # Mann-Whitney U (Não Paramétrico) com Correção de Bonferroni
            stat_mw, p_mw = stats.mannwhitneyu(data1, data2)
            p_mw_adj = min(p_mw * num_comparacoes, 1.0)
            
            posthoc_results.append({
                'Par Comparado': f"{var1} x {var2}",
                'Homogêneos entre si?': 'Sim' if p_lev_pair > 0.05 else 'Não',
                'p-valor T-Test (Ajustado)': p_t_adj,
                'Dif. Sig. Paramétrica?': 'Sim' if p_t_adj < 0.05 else 'Não',
                'p-valor Mann-Whit. (Ajustado)': p_mw_adj,
                'Dif. Sig. Não Paramétrica?': 'Sim' if p_mw_adj < 0.05 else 'Não'
            })
            
        self.resultados['Post-Hoc_Pareado'] = pd.DataFrame(posthoc_results)

        # 6. Relatório Interpretativo e Lógica de Decisão
        teste_ideal = "ANOVA (Paramétrico)" if (normalidade_met and homocedasticidade_met) else "Kruskal-Wallis (Não Paramétrico)"
        
        relatorio = [
            {"Critério": "Normalidade dos Dados", "Resultado": "Atingida" if normalidade_met else "Violada (Pelo menos um grupo não é normal)"},
            {"Critério": "Homogeneidade das Variâncias (Geral)", "Resultado": "Atingida" if homocedasticidade_met else "Violada (Variâncias heterogêneas)"},
            {"Critério": "Teste Estatístico Recomendado", "Resultado": teste_ideal},
            {"Critério": "Conclusão (p-valor ANOVA)", "Resultado": f"{p_anova:.5f} -> {'Diferença Significativa Geral' if p_anova < 0.05 else 'Sem Diferença Significativa Geral'}"},
            {"Critério": "Conclusão (p-valor Kruskal)", "Resultado": f"{p_kruskal:.5f} -> {'Diferença Significativa Geral' if p_kruskal < 0.05 else 'Sem Diferença Significativa Geral'}"},
            {"Critério": "Nota sobre o Post-Hoc", "Resultado": "Verifique a guia 'Post-Hoc_Pareado' para ver exatamente quais grupos diferem entre si."}
        ]
        self.resultados['Relatorio_Final'] = pd.DataFrame(relatorio)

    def exportar_excel(self, caminho_salvar):
        if not self.resultados:
            raise ValueError("Nenhuma análise para exportar.")

        try:
            with pd.ExcelWriter(caminho_salvar, engine='xlsxwriter') as writer:
                workbook = writer.book
                
                # Formatadores de estilo corporativo
                header_format = workbook.add_format({
                    'bold': True, 'bottom': 1, 'bg_color': '#F2F2F2', 'border_color': '#000000'
                })
                cell_format = workbook.add_format({
                    'num_format': '#,##0.00000', 'right': 1, 'left': 1, 'border_color': '#D9D9D9'
                })
                
                for nome_planilha, df in self.resultados.items():
                    # Para a descritiva, o index é o nome da variável, precisa ser resetado para exportação limpa
                    if nome_planilha == 'Descritiva':
                        df = df.reset_index().rename(columns={'index': 'Variável'})
                        
                    df.to_excel(writer, sheet_name=nome_planilha, index=False, startrow=1, header=False)
                    worksheet = writer.sheets[nome_planilha]
                    
                    # Aplica formatação de cabeçalho
                    for col_num, value in enumerate(df.columns.values):
                        worksheet.write(0, col_num, value, header_format)
                        
                    # Aplica formatação de células e largura das colunas
                    for i, col in enumerate(df.columns):
                        max_len = max(df[col].astype(str).map(len).max(), len(str(col))) + 2
                        worksheet.set_column(i, i, max_len, cell_format)
                        
            return True
        except Exception as e:
            raise Exception(f"Erro ao exportar: {str(e)}")


# ==========================================
# VIEW: Interface Gráfica (GUI)
# ==========================================
class EstatisticaView(tk.Tk):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Análise Estatística de Coordenadas")
        self.geometry("500x600")
        
        # Variáveis de UI
        self.caminho_arquivo_var = tk.StringVar(value="Nenhum arquivo selecionado")
        self.checkboxes = {}

        # Configuração do sistema de Abas (Guias)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Aba 1: Análise (Layout Original)
        self.aba_analise = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.aba_analise, text="Análise")

        # Aba 2: Sobre (Autoria)
        self.aba_sobre = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.aba_sobre, text="Sobre")

        self._construir_interface()
        self._construir_aba_sobre()

    def _construir_interface(self):
        # Secção de Arquivo
        frame_arquivo = ttk.LabelFrame(self.aba_analise, text=" 1. Importação de Dados ", padding=10)
        frame_arquivo.pack(fill="x", pady=(0, 10))

        ttk.Label(frame_arquivo, textvariable=self.caminho_arquivo_var, wraplength=350).pack(side="left", fill="x", expand=True)
        ttk.Button(frame_arquivo, text="Procurar Excel", command=self.controller.selecionar_arquivo).pack(side="right")

        # Secção de Variáveis
        self.frame_vars = ttk.LabelFrame(self.aba_analise, text=" 2. Seleção de Variáveis (Mínimo 2) ", padding=10)
        self.frame_vars.pack(fill="both", expand=True, pady=10)
        
        # Container para os checkboxes (Scrollable)
        self.canvas_vars = tk.Canvas(self.frame_vars)
        self.scrollbar = ttk.Scrollbar(self.frame_vars, orient="vertical", command=self.canvas_vars.yview)
        self.scrollable_frame = ttk.Frame(self.canvas_vars)

        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas_vars.configure(scrollregion=self.canvas_vars.bbox("all")))
        self.canvas_vars.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas_vars.configure(yscrollcommand=self.scrollbar.set)

        self.canvas_vars.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Secção de Ações
        frame_acoes = ttk.Frame(self.aba_analise)
        frame_acoes.pack(fill="x", pady=(10, 0))

        self.btn_analisar = ttk.Button(frame_acoes, text="▶ Executar Análise", state="disabled", command=self.controller.analisar)
        self.btn_analisar.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.btn_exportar = ttk.Button(frame_acoes, text="💾 Exportar Relatório Excel", state="disabled", command=self.controller.exportar)
        self.btn_exportar.pack(side="right", fill="x", expand=True, padx=(5, 0))

        # Status
        self.status_var = tk.StringVar(value="Aguardando importação...")
        ttk.Label(self.aba_analise, textvariable=self.status_var, font=("TkDefaultFont", 9, "italic")).pack(side="bottom", pady=10)

    def _construir_aba_sobre(self):
        # Secção de Informações do Autor
        frame_info = ttk.Frame(self.aba_sobre)
        frame_info.pack(expand=True)

        ttk.Label(frame_info, text="Desenvolvido por Philipe Sampaio Lima", font=("TkDefaultFont", 12, "bold")).pack(pady=(0, 15))
        
        ttk.Label(frame_info, text="github: oldboy465", font=("TkDefaultFont", 10)).pack(pady=2)
        ttk.Label(frame_info, text="email: cienciaegestao@gmail.com", font=("TkDefaultFont", 10)).pack(pady=2)
        ttk.Label(frame_info, text="instagram: cienciaegestaoph", font=("TkDefaultFont", 10)).pack(pady=2)
        
        # Link clicável para o WhatsApp Web
        lbl_wpp = tk.Label(frame_info, text="whatsapp +55 989 8250 6920", font=("TkDefaultFont", 10, "underline"), fg="blue", cursor="hand2")
        lbl_wpp.pack(pady=10)
        lbl_wpp.bind("<Button-1>", lambda e: webbrowser.open("https://web.whatsapp.com/send?phone=5598982506920"))

    def atualizar_lista_variaveis(self, variaveis):
        # Limpa checkboxes antigos
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.checkboxes.clear()

        # Cria novos
        for var in variaveis:
            var_state = tk.BooleanVar(value=False)
            chk = ttk.Checkbutton(self.scrollable_frame, text=var, variable=var_state)
            chk.pack(anchor="w", pady=2)
            self.checkboxes[var] = var_state
            
        self.btn_analisar.config(state="normal")

    def obter_variaveis_selecionadas(self):
        return [var for var, state in self.checkboxes.items() if state.get()]


# ==========================================
# CONTROLLER: Orquestração MVC
# ==========================================
class EstatisticaController:
    def __init__(self):
        self.model = EstatisticaModel()
        self.view = EstatisticaView(self)

    def executar(self):
        self.view.mainloop()

    def selecionar_arquivo(self):
        caminho = filedialog.askopenfilename(
            title="Selecione o arquivo Excel",
            filetypes=[("Arquivos Excel", "*.xlsx *.xls")]
        )
        if caminho:
            self.view.caminho_arquivo_var.set(os.path.basename(caminho))
            self.view.status_var.set("Carregando dados...")
            try:
                self.model.carregar_dados(caminho)
                self.view.atualizar_lista_variaveis(self.model.variaveis_disponiveis)
                self.view.status_var.set(f"{len(self.model.variaveis_disponiveis)} variáveis encontradas.")
            except Exception as e:
                messagebox.showerror("Erro de Leitura", str(e))
                self.view.status_var.set("Erro ao carregar dados.")

    def analisar(self):
        selecionadas = self.view.obter_variaveis_selecionadas()
        if len(selecionadas) < 2:
            messagebox.showwarning("Aviso", "Selecione pelo menos 2 variáveis para comparar.")
            return

        self.view.status_var.set("Executando testes estatísticos...")
        self.view.update()

        try:
            self.model.executar_analise(selecionadas)
            self.view.btn_exportar.config(state="normal")
            messagebox.showinfo("Sucesso", "Análise concluída com sucesso! Você já pode exportar os resultados.")
            self.view.status_var.set("Análise concluída.")
        except Exception as e:
            messagebox.showerror("Erro na Análise", str(e))
            self.view.status_var.set("Erro na execução dos testes.")

    def exportar(self):
        caminho_salvar = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
            title="Salvar Relatório Como"
        )
        
        if caminho_salvar:
            self.view.status_var.set("Gerando relatório Excel...")
            self.view.update()
            try:
                self.model.exportar_excel(caminho_salvar)
                messagebox.showinfo("Exportado", f"Relatório salvo com sucesso em:\n{caminho_salvar}")
                self.view.status_var.set("Exportação concluída.")
            except Exception as e:
                messagebox.showerror("Erro de Exportação", str(e))
                self.view.status_var.set("Erro ao exportar arquivo.")


# ==========================================
# EXECUÇÃO DO PROGRAMA
# ==========================================
if __name__ == "__main__":
    app = EstatisticaController()
    app.executar()