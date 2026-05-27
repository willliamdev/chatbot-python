# Chatbot E-commerce (Stack Python)

## 1. Consulta de Pedidos (Mapeamento via API/JSON)

- Fonte de Dados: Um arquivo pedidos.json contendo ID_Pedido, Status, Data_Atualizacao e Localizacao.
- Processamento: O bot solicita o número do pedido, carrega o arquivo JSON e realiza uma busca pela chave correspondente.
- Saída: Se encontrado, o bot retorna o status formatado (Ex: "Seu pedido está em rota de entrega"). Caso contrário, trata o erro informando que o ID é inválido.

## 2. Motor de Recomendações (Histórico via JSON)

Lógica de personalização baseada em persistência de dados simples para simular o aprendizado de perfil.

- Armazenamento: Um arquivo usuarios.json que armazena o user_id e uma lista das últimas categorias navegadas (Ex: ["eletronicos", "hardware"]).
- Lógica de Sugestão: O script lê o histórico do usuário, identifica a última categoria de interesse e cruza com uma lista de ofertas atuais.    
- Exemplo: Se o último item visto foi do setor de "Games", o bot encerra o atendimento sugerindo um cupom para periféricos gamer.

## 3. Análise de Sentimento e Tom de Voz

Implementação de análise léxica para classificar o nível de satisfação do cliente em tempo real.
- Mecanismo: Utilização de uma biblioteca leve de NLP ou dicionário de termos críticos (Ex: "atraso", "péssimo", "estorno").
- Adaptação de Resposta:
	- Sentimento Neutro/Positivo: O bot segue o fluxo automatizado com tom casual.
	- Sentimento Negativo: O bot interrompe o fluxo de vendas, adota um tom formal/empático e aciona o protocolo de Transbordo.

## 4. Fluxograma da Jornada do Usuário

![fluxograma](img/fluxogram.png)


## 5. KPIs (Indicadores Chave de Desempenho)

Para medir a eficiência da solução, o script gera logs que alimentam os seguintes indicadores:
- Taxa de Resolução Automática: Percentual de consultas de pedidos feitas com sucesso via JSON.
- Volume de Transbordo: Quantidade de usuários direcionados ao suporte humano por análise de sentimento negativa.
- Acurácia da Recomendação: Frequência com que o produto sugerido pertence à última categoria de interesse do usuário.
