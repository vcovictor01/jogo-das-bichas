--
-- PostgreSQL database dump
--

\restrict AeTygSuhdNLL9ZX41CHIBtk1Fupvh7GFoQVQvQDJEs6M0EAzFCJkmqqqr7aOmDR

-- Dumped from database version 17.11 (Ubuntu 17.11-1.pgdg24.04+2)
-- Dumped by pg_dump version 17.11 (Ubuntu 17.11-1.pgdg24.04+2)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: aposta; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.aposta (
    id_aposta integer NOT NULL,
    id integer NOT NULL,
    id_rodada integer NOT NULL,
    palpite character varying(60) NOT NULL,
    premio numeric(12,2) DEFAULT 0 NOT NULL,
    valor_apostado numeric(12,2) NOT NULL,
    odd numeric(6,2) NOT NULL,
    status character varying(15) NOT NULL,
    data_hora timestamp without time zone NOT NULL,
    CONSTRAINT aposta_odd_check CHECK ((odd >= (1)::numeric)),
    CONSTRAINT aposta_premio_check CHECK ((premio >= (0)::numeric)),
    CONSTRAINT aposta_status_check CHECK (((status)::text = ANY ((ARRAY['Pendente'::character varying, 'Ganha'::character varying, 'Perdida'::character varying, 'Cancelada'::character varying])::text[]))),
    CONSTRAINT aposta_valor_apostado_check CHECK ((valor_apostado > (0)::numeric))
);


ALTER TABLE public.aposta OWNER TO postgres;

--
-- Name: carteira; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.carteira (
    id_carteira integer NOT NULL,
    id integer NOT NULL,
    saldo_atual numeric(12,2) DEFAULT 0 NOT NULL,
    ultima_atualizacao timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT carteira_saldo_atual_check CHECK ((saldo_atual >= (0)::numeric))
);


ALTER TABLE public.carteira OWNER TO postgres;

--
-- Name: conquista; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.conquista (
    id_conquista integer NOT NULL,
    descricao character varying(200) NOT NULL
);


ALTER TABLE public.conquista OWNER TO postgres;

--
-- Name: endereco; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.endereco (
    id integer NOT NULL,
    cep character(8) NOT NULL,
    cidade character varying(60) NOT NULL,
    rua character varying(100) NOT NULL,
    bairro character varying(60) NOT NULL,
    numero character varying(10) NOT NULL,
    estado character(2) NOT NULL
);


ALTER TABLE public.endereco OWNER TO postgres;

--
-- Name: jogador; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.jogador (
    id integer NOT NULL,
    nome character varying(100) NOT NULL,
    cpf character(11) NOT NULL,
    email character varying(120) NOT NULL,
    data_nascimento date NOT NULL,
    data_cadastro date DEFAULT CURRENT_DATE NOT NULL,
    status character varying(15) DEFAULT 'Ativo'::character varying NOT NULL,
    telefone character varying(15),
    CONSTRAINT jogador_status_check CHECK (((status)::text = ANY ((ARRAY['Ativo'::character varying, 'Inativo'::character varying, 'Suspenso'::character varying, 'Banido'::character varying])::text[])))
);


ALTER TABLE public.jogador OWNER TO postgres;

--
-- Name: jogo; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.jogo (
    id_jogo integer NOT NULL,
    nome character varying(80) NOT NULL,
    categoria character varying(40) NOT NULL,
    descricao character varying(255),
    retorno numeric(6,2) NOT NULL,
    quantidade_min_participantes integer NOT NULL,
    quantidade_max_participantes integer NOT NULL,
    valor_min_apostado numeric(10,2) NOT NULL,
    CONSTRAINT jogo_check CHECK ((quantidade_max_participantes >= quantidade_min_participantes)),
    CONSTRAINT jogo_quantidade_min_participantes_check CHECK ((quantidade_min_participantes >= 1)),
    CONSTRAINT jogo_retorno_check CHECK ((retorno > (0)::numeric)),
    CONSTRAINT jogo_valor_min_apostado_check CHECK ((valor_min_apostado > (0)::numeric))
);


ALTER TABLE public.jogo OWNER TO postgres;

--
-- Name: jogo_ao_vivo; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.jogo_ao_vivo (
    id_jogo integer NOT NULL,
    idioma character varying(30) NOT NULL,
    url character varying(255) NOT NULL
);


ALTER TABLE public.jogo_ao_vivo OWNER TO postgres;

--
-- Name: jogo_rng; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.jogo_rng (
    id_jogo integer NOT NULL,
    algoritmo_seed character varying(60) NOT NULL,
    rtp numeric(5,2) NOT NULL,
    CONSTRAINT jogo_rng_rtp_check CHECK (((rtp >= (0)::numeric) AND (rtp <= (100)::numeric)))
);


ALTER TABLE public.jogo_rng OWNER TO postgres;

--
-- Name: obtem_conquista; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.obtem_conquista (
    id integer NOT NULL,
    id_conquista integer NOT NULL,
    data_hora timestamp without time zone NOT NULL
);


ALTER TABLE public.obtem_conquista OWNER TO postgres;

--
-- Name: relatorio_jogador; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.relatorio_jogador (
    id_relatorio_jogador integer NOT NULL,
    id integer NOT NULL,
    total_creditos_apostados numeric(14,2) DEFAULT 0 NOT NULL,
    total_partidas_jogadas integer DEFAULT 0 NOT NULL,
    total_creditos_ganhos numeric(14,2) DEFAULT 0 NOT NULL,
    quantidade_vitorias integer DEFAULT 0 NOT NULL,
    jogo_mais_jogado character varying(80),
    maior_ganho_gerado numeric(14,2) DEFAULT 0 NOT NULL
);


ALTER TABLE public.relatorio_jogador OWNER TO postgres;

--
-- Name: relatorio_jogo; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.relatorio_jogo (
    id_relatorio_jogo integer NOT NULL,
    id_jogo integer NOT NULL,
    taxa_retorno_rtp numeric(5,2),
    quantidade_rodadas_realizadas integer DEFAULT 0 NOT NULL,
    volume_creditos_apostados numeric(14,2) DEFAULT 0 NOT NULL,
    total_premios_distribuidos numeric(14,2) DEFAULT 0 NOT NULL,
    maior_ganho_gerado numeric(14,2) DEFAULT 0 NOT NULL
);


ALTER TABLE public.relatorio_jogo OWNER TO postgres;

--
-- Name: rodada; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.rodada (
    id_rodada integer NOT NULL,
    id_jogo integer NOT NULL,
    data_hora_inicio timestamp without time zone NOT NULL,
    data_hora_termino timestamp without time zone,
    resultado character varying(100),
    CONSTRAINT rodada_check CHECK (((data_hora_termino IS NULL) OR (data_hora_termino > data_hora_inicio)))
);


ALTER TABLE public.rodada OWNER TO postgres;

--
-- Name: tags; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.tags (
    tag character varying(30) NOT NULL,
    id_jogo integer NOT NULL
);


ALTER TABLE public.tags OWNER TO postgres;

--
-- Name: transacao; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.transacao (
    id_carteira integer NOT NULL,
    data_hora timestamp without time zone NOT NULL,
    id_carteira_destino integer,
    valor numeric(12,2) NOT NULL,
    tipo character varying(20) NOT NULL,
    status character varying(15) NOT NULL,
    CONSTRAINT transacao_check CHECK (((id_carteira_destino IS NULL) OR (id_carteira_destino <> id_carteira))),
    CONSTRAINT transacao_status_check CHECK (((status)::text = ANY ((ARRAY['Pendente'::character varying, 'Concluida'::character varying, 'Cancelada'::character varying, 'Falhou'::character varying])::text[]))),
    CONSTRAINT transacao_tipo_check CHECK (((tipo)::text = ANY ((ARRAY['Deposito'::character varying, 'Saque'::character varying, 'Transferencia'::character varying, 'Aposta'::character varying, 'Premio'::character varying])::text[]))),
    CONSTRAINT transacao_valor_check CHECK ((valor > (0)::numeric))
);


ALTER TABLE public.transacao OWNER TO postgres;

--
-- Data for Name: aposta; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.aposta (id_aposta, id, id_rodada, palpite, premio, valor_apostado, odd, status, data_hora) FROM stdin;
1	1	1	Numero 17	175.00	5.00	35.00	Ganha	2025-10-07 20:00:30
2	2	1	Vermelho	0.00	20.00	2.00	Perdida	2025-10-07 20:00:45
3	3	2	Jogador	0.00	50.00	2.00	Perdida	2025-10-07 20:10:20
4	5	3	Jogador	97.50	50.00	1.95	Ganha	2025-10-08 21:00:15
5	6	4	Cartela 0412	0.00	300.00	1.00	Perdida	2025-10-08 21:30:10
6	3	5	Tartaruga	160.00	20.00	8.00	Ganha	2025-10-09 19:00:20
7	8	7	Linha central	100.00	4.00	25.00	Ganha	2025-10-10 18:00:10
8	9	8	Saque em 2.00x	0.00	10.00	2.00	Perdida	2025-10-10 18:30:05
9	6	9	Casa 5	0.00	100.00	1.50	Perdida	2025-10-11 17:00:12
10	1	10	Preto	0.00	15.00	2.00	Perdida	2025-10-12 20:00:08
11	8	11	Coroa	19.80	10.00	1.98	Ganha	2025-10-13 19:50:20
12	5	12	Grupo 10	0.00	25.00	18.00	Pendente	2025-10-13 20:00:30
\.


--
-- Data for Name: carteira; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.carteira (id_carteira, id, saldo_atual, ultima_atualizacao) FROM stdin;
1	1	1500.00	2025-11-01 10:15:00
2	2	320.50	2025-11-02 14:40:00
3	3	2750.00	2025-11-03 09:05:00
4	4	0.00	2025-10-20 18:30:00
5	5	980.75	2025-11-04 21:10:00
6	6	5400.00	2025-11-05 16:25:00
7	7	50.00	2025-09-12 11:00:00
8	8	760.00	2025-11-06 19:45:00
9	9	1220.30	2025-11-07 13:20:00
10	10	0.00	2025-08-30 08:00:00
\.


--
-- Data for Name: conquista; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.conquista (id_conquista, descricao) FROM stdin;
1	Primeira aposta realizada
2	Primeira vitoria
3	Dez apostas realizadas
4	Cinco vitorias consecutivas
5	Primeiro deposito
6	Acumulou 5000 creditos de saldo
7	Jogou em todas as categorias
8	Maior ganho em uma unica aposta
9	Cem apostas realizadas
10	Participou de um jogo ao vivo
\.


--
-- Data for Name: endereco; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.endereco (id, cep, cidade, rua, bairro, numero, estado) FROM stdin;
1	60115000	Fortaleza	Rua Barao de Studart	Aldeota	1200	CE
2	60175047	Fortaleza	Av. Santos Dumont	Meireles	850	CE
3	60811905	Fortaleza	Rua Padre Valdevino	Joaquim Tavora	45	CE
4	61600000	Caucaia	Rua Sao Jose	Centro	300	CE
5	60192345	Fortaleza	Rua Silva Jatahy	Meireles	77	CE
6	60420670	Fortaleza	Av. da Universidade	Benfica	2300	CE
7	61900000	Maracanau	Av. Mendel Steinbruch	Centro	510	CE
8	60822285	Fortaleza	Rua Jose Hipolito	Papicu	129	CE
9	50030230	Recife	Rua da Aurora	Boa Vista	98	PE
10	01310100	Sao Paulo	Av. Paulista	Bela Vista	1578	SP
\.


--
-- Data for Name: jogador; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.jogador (id, nome, cpf, email, data_nascimento, data_cadastro, status, telefone) FROM stdin;
1	Ana Beatriz Souza	11122233301	ana.souza@email.com	1998-03-14	2025-01-10	Ativo	85988110001
2	Bruno Carvalho Lima	11122233302	bruno.lima@email.com	1995-07-22	2025-01-15	Ativo	85988110002
3	Carla Menezes Rocha	11122233303	carla.rocha@email.com	2000-11-05	2025-02-01	Ativo	85988110003
4	Daniel Pereira Alves	11122233304	daniel.alves@email.com	1992-01-30	2025-02-12	Suspenso	85988110004
5	Eduarda Nogueira	11122233305	eduarda.nog@email.com	1999-09-18	2025-03-03	Ativo	85988110005
6	Felipe Araujo Costa	11122233306	felipe.costa@email.com	1990-05-09	2025-03-20	Ativo	85988110006
7	Gabriela Martins	11122233307	gabi.martins@email.com	2001-12-27	2025-04-08	Inativo	85988110007
8	Henrique Barros	11122233308	henrique.b@email.com	1996-04-02	2025-04-25	Ativo	85988110008
9	Isabela Freitas	11122233309	isabela.f@email.com	1997-08-16	2025-05-11	Ativo	85988110009
10	Joao Victor Ferreira	11122233310	joao.ferreira@email.com	1994-10-21	2025-06-01	Banido	85988110010
\.


--
-- Data for Name: jogo; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.jogo (id_jogo, nome, categoria, descricao, retorno, quantidade_min_participantes, quantidade_max_participantes, valor_min_apostado) FROM stdin;
1	Roleta Ao Vivo Brasil	Roleta	Roleta europeia com crupie ao vivo	35.00	1	100	1.00
2	Blackjack VIP	Cartas	Mesa de blackjack com crupie ao vivo	2.00	1	7	5.00
3	Bacara Ao Vivo	Cartas	Bacara classico transmitido em tempo real	1.95	1	50	5.00
4	Poker Texas Hold'em	Poker	Mesa de poker com ate 9 jogadores	9.00	2	9	10.00
5	Bingo da Sorte	Bingo	Bingo ao vivo com sorteio de bolas	50.00	5	200	2.00
6	Corrida de Bichos	Corrida	Aposta em animais virtuais transmitidos ao vivo	8.00	1	100	1.00
7	Dados Ao Vivo	Dados	Sic Bo com dados lancados ao vivo	30.00	1	80	1.00
8	Roda da Fortuna	Game Show	Roda gigante com multiplicadores	40.00	1	500	1.00
9	Dragon Tiger Live	Cartas	Duelo de cartas rapido ao vivo	2.00	1	60	2.00
10	Loteria Instantanea Live	Loteria	Sorteio ao vivo a cada cinco minutos	100.00	1	300	1.00
11	Slots Selva Dourada	Slots	Caca-niqueis virtual tematico	20.00	1	1	0.50
12	Slots Bichos da Sorte	Slots	Slot com simbolos de animais	25.00	1	1	0.50
13	Crash Foguete	Crash	Multiplicador sobe ate o crash	100.00	1	1	1.00
14	Mines Tesouro	Mines	Escolha casas sem minas	50.00	1	1	1.00
15	Dice Classico	Dados	Aposta em faixa de resultado do dado	10.00	1	1	0.50
16	Plinko Bichas	Plinko	Bolinha cai entre pinos com multiplicadores	15.00	1	1	1.00
17	Roleta Virtual	Roleta	Roleta com resultado gerado por RNG	35.00	1	1	0.50
18	Blackjack Virtual	Cartas	Blackjack contra a banca automatica	2.00	1	1	1.00
19	Cara ou Coroa	Moeda	Aposta simples em dois resultados	1.98	1	1	0.50
20	Jogo do Bicho Digital	Loteria	Sorteio de grupos de animais por RNG	18.00	1	1	1.00
\.


--
-- Data for Name: jogo_ao_vivo; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.jogo_ao_vivo (id_jogo, idioma, url) FROM stdin;
1	Portugues	https://live.jogodasbichas.example/roleta-brasil
2	Portugues	https://live.jogodasbichas.example/blackjack-vip
3	Ingles	https://live.jogodasbichas.example/bacara
4	Ingles	https://live.jogodasbichas.example/poker-holdem
5	Portugues	https://live.jogodasbichas.example/bingo-sorte
6	Portugues	https://live.jogodasbichas.example/corrida-bichos
7	Espanhol	https://live.jogodasbichas.example/dados-live
8	Ingles	https://live.jogodasbichas.example/roda-fortuna
9	Ingles	https://live.jogodasbichas.example/dragon-tiger
10	Portugues	https://live.jogodasbichas.example/loteria-live
\.


--
-- Data for Name: jogo_rng; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.jogo_rng (id_jogo, algoritmo_seed, rtp) FROM stdin;
11	Mersenne Twister	96.00
12	Mersenne Twister	95.50
13	HMAC-SHA256	97.00
14	HMAC-SHA256	96.50
15	ChaCha20	98.00
16	ChaCha20	97.50
17	Xoshiro256	97.30
18	Xoshiro256	99.50
19	ChaCha20	98.50
20	Mersenne Twister	92.00
\.


--
-- Data for Name: obtem_conquista; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.obtem_conquista (id, id_conquista, data_hora) FROM stdin;
1	5	2025-10-01 09:01:00
1	1	2025-10-02 20:10:00
2	5	2025-10-02 10:31:00
3	5	2025-10-03 11:16:00
3	1	2025-10-04 21:00:00
3	2	2025-10-04 21:30:00
5	1	2025-10-07 20:46:00
6	5	2025-10-06 12:01:00
6	6	2025-10-06 12:02:00
6	10	2025-10-08 21:12:00
8	2	2025-10-10 18:01:00
9	5	2025-10-11 17:26:00
\.


--
-- Data for Name: relatorio_jogador; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.relatorio_jogador (id_relatorio_jogador, id, total_creditos_apostados, total_partidas_jogadas, total_creditos_ganhos, quantidade_vitorias, jogo_mais_jogado, maior_ganho_gerado) FROM stdin;
1	1	20.00	2	175.00	1	Roleta Ao Vivo Brasil	175.00
2	2	20.00	1	0.00	0	Roleta Ao Vivo Brasil	0.00
3	3	70.00	2	160.00	1	Corrida de Bichos	160.00
4	4	0.00	0	0.00	0	\N	0.00
5	5	75.00	2	97.50	1	Bacara Ao Vivo	97.50
6	6	400.00	2	0.00	0	Bingo da Sorte	0.00
7	7	0.00	0	0.00	0	\N	0.00
8	8	14.00	2	119.80	2	Slots Bichos da Sorte	100.00
9	9	10.00	1	0.00	0	Crash Foguete	0.00
10	10	0.00	0	0.00	0	\N	0.00
\.


--
-- Data for Name: relatorio_jogo; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.relatorio_jogo (id_relatorio_jogo, id_jogo, taxa_retorno_rtp, quantidade_rodadas_realizadas, volume_creditos_apostados, total_premios_distribuidos, maior_ganho_gerado) FROM stdin;
1	1	\N	1	25.00	175.00	175.00
2	2	\N	1	50.00	0.00	0.00
3	3	\N	1	50.00	97.50	97.50
4	5	\N	1	300.00	0.00	0.00
5	6	\N	1	20.00	160.00	160.00
6	11	96.00	1	0.00	0.00	0.00
7	12	95.50	1	4.00	100.00	100.00
8	13	97.00	1	10.00	0.00	0.00
9	14	96.50	1	100.00	0.00	0.00
10	19	98.50	1	10.00	19.80	19.80
\.


--
-- Data for Name: rodada; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.rodada (id_rodada, id_jogo, data_hora_inicio, data_hora_termino, resultado) FROM stdin;
1	1	2025-10-07 20:00:00	2025-10-07 20:02:00	Numero 17 (preto)
2	2	2025-10-07 20:10:00	2025-10-07 20:15:00	Banca venceu
3	3	2025-10-08 21:00:00	2025-10-08 21:03:00	Jogador venceu
4	5	2025-10-08 21:30:00	2025-10-08 21:50:00	Cartela 0412 venceu
5	6	2025-10-09 19:00:00	2025-10-09 19:05:00	Tartaruga em 1o lugar
6	11	2025-10-09 22:00:00	2025-10-09 22:01:00	Sem combinacao
7	12	2025-10-10 18:00:00	2025-10-10 18:01:00	Tres macacos (premio x5)
8	13	2025-10-10 18:30:00	2025-10-10 18:31:00	Crash em 1.85x
9	14	2025-10-11 17:00:00	2025-10-11 17:02:00	Mina na 3a casa
10	17	2025-10-12 20:00:00	2025-10-12 20:01:00	Numero 0 (verde)
11	19	2025-10-13 19:50:00	2025-10-13 19:51:00	Coroa
12	20	2025-10-13 20:00:00	2025-10-13 20:05:00	Grupo 10 - Coelho
\.


--
-- Data for Name: tags; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.tags (tag, id_jogo) FROM stdin;
ao vivo	1
classico	1
cartas	2
vip	2
multiplayer	4
rapido	9
slot	11
slot	12
animais	12
crash	13
animais	20
rng	20
\.


--
-- Data for Name: transacao; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.transacao (id_carteira, data_hora, id_carteira_destino, valor, tipo, status) FROM stdin;
1	2025-10-01 09:00:00	\N	1000.00	Deposito	Concluida
2	2025-10-02 10:30:00	\N	500.00	Deposito	Concluida
3	2025-10-03 11:15:00	\N	3000.00	Deposito	Concluida
1	2025-10-05 15:20:00	2	200.00	Transferencia	Concluida
6	2025-10-06 12:00:00	\N	6000.00	Deposito	Concluida
5	2025-10-07 20:45:00	\N	50.00	Aposta	Concluida
6	2025-10-08 21:10:00	\N	300.00	Aposta	Concluida
3	2025-10-09 22:30:00	\N	250.00	Saque	Concluida
8	2025-10-10 18:00:00	\N	100.00	Premio	Concluida
9	2025-10-11 17:25:00	\N	400.00	Deposito	Pendente
4	2025-10-12 08:40:00	\N	150.00	Saque	Cancelada
6	2025-10-13 19:55:00	8	120.00	Transferencia	Concluida
\.


--
-- Name: aposta aposta_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aposta
    ADD CONSTRAINT aposta_pkey PRIMARY KEY (id_aposta);


--
-- Name: carteira carteira_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.carteira
    ADD CONSTRAINT carteira_id_key UNIQUE (id);


--
-- Name: carteira carteira_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.carteira
    ADD CONSTRAINT carteira_pkey PRIMARY KEY (id_carteira);


--
-- Name: conquista conquista_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.conquista
    ADD CONSTRAINT conquista_pkey PRIMARY KEY (id_conquista);


--
-- Name: endereco endereco_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.endereco
    ADD CONSTRAINT endereco_pkey PRIMARY KEY (id);


--
-- Name: jogador jogador_cpf_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogador
    ADD CONSTRAINT jogador_cpf_key UNIQUE (cpf);


--
-- Name: jogador jogador_email_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogador
    ADD CONSTRAINT jogador_email_key UNIQUE (email);


--
-- Name: jogador jogador_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogador
    ADD CONSTRAINT jogador_pkey PRIMARY KEY (id);


--
-- Name: jogo_ao_vivo jogo_ao_vivo_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogo_ao_vivo
    ADD CONSTRAINT jogo_ao_vivo_pkey PRIMARY KEY (id_jogo);


--
-- Name: jogo jogo_nome_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogo
    ADD CONSTRAINT jogo_nome_key UNIQUE (nome);


--
-- Name: jogo jogo_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogo
    ADD CONSTRAINT jogo_pkey PRIMARY KEY (id_jogo);


--
-- Name: jogo_rng jogo_rng_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogo_rng
    ADD CONSTRAINT jogo_rng_pkey PRIMARY KEY (id_jogo);


--
-- Name: obtem_conquista obtem_conquista_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.obtem_conquista
    ADD CONSTRAINT obtem_conquista_pkey PRIMARY KEY (id, id_conquista);


--
-- Name: relatorio_jogador relatorio_jogador_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.relatorio_jogador
    ADD CONSTRAINT relatorio_jogador_pkey PRIMARY KEY (id_relatorio_jogador);


--
-- Name: relatorio_jogo relatorio_jogo_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.relatorio_jogo
    ADD CONSTRAINT relatorio_jogo_pkey PRIMARY KEY (id_relatorio_jogo);


--
-- Name: rodada rodada_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.rodada
    ADD CONSTRAINT rodada_pkey PRIMARY KEY (id_rodada);


--
-- Name: tags tags_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.tags
    ADD CONSTRAINT tags_pkey PRIMARY KEY (tag, id_jogo);


--
-- Name: transacao transacao_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transacao
    ADD CONSTRAINT transacao_pkey PRIMARY KEY (id_carteira, data_hora);


--
-- Name: aposta aposta_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aposta
    ADD CONSTRAINT aposta_id_fkey FOREIGN KEY (id) REFERENCES public.jogador(id);


--
-- Name: aposta aposta_id_rodada_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.aposta
    ADD CONSTRAINT aposta_id_rodada_fkey FOREIGN KEY (id_rodada) REFERENCES public.rodada(id_rodada);


--
-- Name: carteira carteira_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.carteira
    ADD CONSTRAINT carteira_id_fkey FOREIGN KEY (id) REFERENCES public.jogador(id) ON DELETE CASCADE;


--
-- Name: endereco endereco_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.endereco
    ADD CONSTRAINT endereco_id_fkey FOREIGN KEY (id) REFERENCES public.jogador(id) ON DELETE CASCADE;


--
-- Name: jogo_ao_vivo jogo_ao_vivo_id_jogo_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogo_ao_vivo
    ADD CONSTRAINT jogo_ao_vivo_id_jogo_fkey FOREIGN KEY (id_jogo) REFERENCES public.jogo(id_jogo) ON DELETE CASCADE;


--
-- Name: jogo_rng jogo_rng_id_jogo_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.jogo_rng
    ADD CONSTRAINT jogo_rng_id_jogo_fkey FOREIGN KEY (id_jogo) REFERENCES public.jogo(id_jogo) ON DELETE CASCADE;


--
-- Name: obtem_conquista obtem_conquista_id_conquista_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.obtem_conquista
    ADD CONSTRAINT obtem_conquista_id_conquista_fkey FOREIGN KEY (id_conquista) REFERENCES public.conquista(id_conquista);


--
-- Name: obtem_conquista obtem_conquista_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.obtem_conquista
    ADD CONSTRAINT obtem_conquista_id_fkey FOREIGN KEY (id) REFERENCES public.jogador(id) ON DELETE CASCADE;


--
-- Name: relatorio_jogador relatorio_jogador_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.relatorio_jogador
    ADD CONSTRAINT relatorio_jogador_id_fkey FOREIGN KEY (id) REFERENCES public.jogador(id) ON DELETE CASCADE;


--
-- Name: relatorio_jogo relatorio_jogo_id_jogo_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.relatorio_jogo
    ADD CONSTRAINT relatorio_jogo_id_jogo_fkey FOREIGN KEY (id_jogo) REFERENCES public.jogo(id_jogo) ON DELETE CASCADE;


--
-- Name: rodada rodada_id_jogo_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.rodada
    ADD CONSTRAINT rodada_id_jogo_fkey FOREIGN KEY (id_jogo) REFERENCES public.jogo(id_jogo);


--
-- Name: tags tags_id_jogo_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.tags
    ADD CONSTRAINT tags_id_jogo_fkey FOREIGN KEY (id_jogo) REFERENCES public.jogo(id_jogo) ON DELETE CASCADE;


--
-- Name: transacao transacao_id_carteira_destino_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transacao
    ADD CONSTRAINT transacao_id_carteira_destino_fkey FOREIGN KEY (id_carteira_destino) REFERENCES public.carteira(id_carteira);


--
-- Name: transacao transacao_id_carteira_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transacao
    ADD CONSTRAINT transacao_id_carteira_fkey FOREIGN KEY (id_carteira) REFERENCES public.carteira(id_carteira);


--
-- PostgreSQL database dump complete
--

\unrestrict AeTygSuhdNLL9ZX41CHIBtk1Fupvh7GFoQVQvQDJEs6M0EAzFCJkmqqqr7aOmDR

