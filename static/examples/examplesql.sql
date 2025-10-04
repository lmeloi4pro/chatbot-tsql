-- Exemplo de Procedure T-SQL Complexa para Testes
-- Arquivo: examplesql.sql
-- Procedure: p_incluir_sinistro_aviso (versão simplificada para exemplo)

IF EXISTS (SELECT TOP 1 1 FROM sys.objects WHERE name = 't_gabarito' and schema_id = (SELECT schema_id FROM sys.schemas WHERE name = 'eng'))
BEGIN
    MERGE eng.t_gabarito AS target
    USING (
        SELECT 3, 'sns.p_incluir_sinistro_aviso', 'bc5EvX0vPoCymZvojZzlT2deaJ6can7XMxNQcQMU+CwtGDsLNdHCwATPkDGDNUk8V2UdzKpYgjgk5xI8NF+RB+6DfjPqubvbaeEwOP1mgJShsOUFYAyYxi0NoiDawe+L2Qur7IPGjXWwTCXVQT6H+N0/rxWKPEB/jbE+3uc1aN5Op4Xr1RCb/BFv+n27113gnHNaqYjHN9e1S1/70Hwz3uzPLjmL21Af1j2lrl6/De4euKx+k345misb8BAMLW6cHuvslv95bOQGQvu1OEZ/uP5Hu4HIFistmgjM++MEhJOMbhCthLnAcTESQruu4e78paNlNSVIbM1Wjkd3T+FWjQ==', 'I4ProPacote ModuloSinistro_20251002104556_HEAD_C'
    ) AS source (id_tp_objeto, nm_objeto, ds_sign, ds_origem)
    ON target.id_tp_objeto = source.id_tp_objeto
       AND target.nm_objeto = source.nm_objeto
    WHEN MATCHED THEN
        UPDATE SET target.ds_sign = source.ds_sign, target.ds_origem = source.ds_origem
    WHEN NOT MATCHED THEN
        INSERT (id_tp_objeto, nm_objeto, ds_sign, ds_origem) VALUES (source.id_tp_objeto, source.nm_objeto, source.ds_sign, source.ds_origem);
END
GO

-- Drop existing procedure if exists
IF OBJECT_ID('[sns].[p_incluir_sinistro_aviso]') IS NOT NULL
    DROP PROCEDURE [sns].[p_incluir_sinistro_aviso];
GO

CREATE PROCEDURE [sns].[p_incluir_sinistro_aviso]
(
    @nr_sinistro BIGINT = NULL OUTPUT,
    @id_sinistro_preaviso INT = NULL,
    @cd_status_operacional VARCHAR(20) = NULL,
    @cd_movimento INT = NULL,
    @id_sinistro_tipo INT = NULL,
    @vl_reserva NUMERIC(19,2) = NULL,
    @dt_comunicado SMALLDATETIME = NULL,
    @dt_ocorrencia SMALLDATETIME = NULL,
    @hr_ocorrencia VARCHAR(5) = NULL,
    @dv_incluir_beneficiarios BIT = NULL,
    @cd_usuario VARCHAR(50) = NULL,
    @cd_empresa INT = NULL,
    @dv_expectativa_oficial BIT = NULL,
    @cd_retorno INT = NULL OUTPUT,
    @nm_retorno VARCHAR(255) = NULL OUTPUT,
    @nr_versao_proc VARCHAR(15) = NULL OUTPUT
)
AS

/*************************************************************************************************************************************
 Módulo         : Sinistro
 Desenvolvedor  : Karoline Pocius
 Data           : 06/07/2020
 Objetivo       : Rotina para inserir um novo Aviso de Sinistro.

 Execução de Teste:
 BEGIN TRAN
 DECLARE @cd_retorno INT, @nm_retorno VARCHAR(200)

 EXEC sns.p_incluir_sinistro_aviso
     @id_sinistro_preaviso = 10,
     @cd_usuario = 'kpocius',
     @cd_retorno = @cd_retorno OUTPUT,
     @nm_retorno = @nm_retorno OUTPUT

 SELECT @nm_retorno, @cd_retorno
 ROLLBACK
**************************************************************************************************************************************/

-- Get version info
SELECT @nr_versao_proc = LTRIM(RTRIM(REPLACE(REPLACE('$Revision: 2025.1002.1032.38 $', 'Revision:', ''), '$', '')))

DECLARE @nm_procedure_versao VARCHAR(100) = 'sns.p_incluir_sinistro_aviso' + ' - ' + @nr_versao_proc

-- Configure session settings
SET NOCOUNT ON
SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED

BEGIN TRY
    -- Declare variables for processing
    DECLARE
        @nr_sinistro_sequencial VARCHAR(8),
        @nr_sinistro_expectativa_sequencial VARCHAR(13),
        @vl_operacao_reais NUMERIC(19,2),
        @vl_cotacao_manual NUMERIC(19,8),
        @id_sin_movto INT,
        @cd_moeda INT,
        @id_produto_cobertura INT,
        @id_cobertura INT,
        @dt_movimento SMALLDATETIME,
        @vl_operacao NUMERIC(19,2),
        @vl_operacao_despesa NUMERIC(19,2),
        @vl_operacao_honorarios NUMERIC(19,2),
        @vl_operacao_sucumbencia NUMERIC(19,2),
        @dv_juridico BIT,
        @nm_pasta_processo_judicial VARCHAR(300),
        @nr_processo_juridico VARCHAR(50),
        @vl_risco_judicial NUMERIC(19,2),
        @vl_causa NUMERIC(19,2),
        @dt_citacao_judicial SMALLDATETIME,
        @id_tp_perda INT,
        @pe_perda_judicial NUMERIC(19,8),
        @pe_sucumbencia NUMERIC(19,8),
        @pe_juros NUMERIC(19,8),
        @nm_autor VARCHAR(100),
        @cd_tipo_pessoa_autor VARCHAR(2),
        @nr_cnpj_cpf_autor VARCHAR(15),
        @cd_uf_processo INT,
        @id_documento INT,
        @id_documento_novo INT,
        @cd_status_sistema INT,
        @id_pessoa_beneficiario INT,
        @id_sinistro_pasta_judicial INT,
        @dt_inicio_juros_judicial SMALLDATETIME,
        @dt_inicio_correcao_judicial SMALLDATETIME,
        @cd_indicador_judicial INT,
        @id_sinistro_judicial INT,
        @dt_ajuizamento DATETIME,
        @cd_uf_juizo INT,
        @nm_cidade_juizo VARCHAR(40),
        @nm_orgao_julgador VARCHAR(200),
        @vl_reclamado NUMERIC(19,2),
        @nm_tp_preaviso_terceiro VARCHAR(3),
        @pe_probabilidade NUMERIC(9,5),
        @id_sin_beneficiario INT,
        @nr_diarias_contratadas INT,
        @fl_tran_inserir_aviso BIT = 0,
        @vl_estimado_carencia NUMERIC(19,2),
        @cd_evento_carencia INT,
        @nm_beneficiarios VARCHAR(800),
        @vl_operacao_judicial NUMERIC(19,2),
        @dv_seguradora BIT,
        @nm_contexto VARCHAR(1000),
        @id_processo INT,
        @dv_regra_110000051 BIT

    -- Check for third party pre-advice
    SELECT @nm_tp_preaviso_terceiro = ISNULL((
        SELECT TOP 1 1
        FROM sns.t_sinistro_pre_aviso
        WHERE nm_pre_aviso_terceiro = 'SIM'
          AND id_sinistro_preaviso = @id_sinistro_preaviso
    ), 0)

    -- Check business rule 110000051
    SELECT @dv_regra_110000051 = ISNULL((
        SELECT ISNULL(tre.fl_regra, 0)
        FROM sns.t_regra tr
        JOIN sns.t_regra_empresa tre ON tre.id_regra = tr.id_regra
        WHERE tr.cd_regra = 110000051
          AND tre.cd_empresa = @cd_empresa
    ), 0)

    -- Update consistencies if not third party
    IF @nm_tp_preaviso_terceiro = 0
    BEGIN
        EXEC sns.p_alterar_pre_aviso_sinistro_reprocessar_consistencias
             @id_sinistro_preaviso = @id_sinistro_preaviso,
             @cd_usuario = @cd_usuario,
             @cd_retorno = @cd_retorno OUTPUT,
             @nm_retorno = @nm_retorno OUTPUT

        IF ISNULL(@cd_retorno, 0) > 0
        BEGIN
            RETURN
        END
    END

    -- Validate phase completion
    IF EXISTS (
        SELECT TOP 1 1
        FROM sns.t_sinistro_pre_aviso tspa
        WHERE tspa.id_sinistro_preaviso = @id_sinistro_preaviso
          AND ISNULL(tspa.nr_fase, 0) < 60
    )
    BEGIN
        SELECT @cd_retorno = 110000140,
               @nm_retorno = dbo.sdkfc_mensagem_erro(@cd_retorno, @cd_usuario, NULL, NULL, NULL, NULL, NULL)
        RETURN
    END

    -- Check for consistency errors
    IF @nm_tp_preaviso_terceiro = 0
    BEGIN
        IF EXISTS (
            SELECT TOP 1 1
            FROM sns.t_sinistro_validacao_consistencia tsvc
            WHERE tsvc.id_sinistro_preaviso = @id_sinistro_preaviso
              AND ISNULL(tsvc.fl_erro, 0) = 1
              AND ISNULL(tsvc.fl_erro_liberado, 0) = 0
        )
        BEGIN
            SELECT @cd_retorno = 110000072,
                   @nm_retorno = dbo.sdkfc_mensagem_erro(@cd_retorno, @cd_usuario, NULL, NULL, NULL, NULL, NULL)
            RETURN
        END
    END

    -- Determine system status based on claim type
    SELECT @cd_status_sistema = CASE
        WHEN @id_sinistro_tipo = 1 THEN 201  -- Regular claim
        WHEN @id_sinistro_tipo = 2 THEN 301  -- Legal claim
        WHEN @id_sinistro_tipo = 4 THEN 401  -- Expected claim
        ELSE NULL
    END

    -- Get accounting movement date
    SELECT @dt_movimento = cm.dt_movimento_contabil
    FROM dbo.corp_modulo cm
    WHERE cm.cd_tp_modulo = 4 -- Claims module

    -- Create temporary tables for processing
    IF OBJECT_ID('tempdb..#tmp_pisa_documento_salvos', 'U') IS NOT NULL
    BEGIN
        DROP TABLE #tmp_pisa_documento_salvos
    END

    CREATE TABLE #tmp_pisa_documento_salvos (id_documento INT)

    IF OBJECT_ID('tempdb..#pisa_documento_id_ecm', 'U') IS NOT NULL
    BEGIN
        DROP TABLE #pisa_documento_id_ecm
    END

    CREATE TABLE #pisa_documento_id_ecm (id_documento INT)

    IF OBJECT_ID('tempdb..#pisa_novo_aviso_sinistro', 'U') IS NOT NULL
    BEGIN
        DROP TABLE #pisa_novo_aviso_sinistro
    END

    CREATE TABLE #pisa_novo_aviso_sinistro (
        nr_sinistro BIGINT,
        id_ramo INT,
        dt_ocorrencia SMALLDATETIME,
        hr_ocorrencia VARCHAR(5),
        dt_comunicado SMALLDATETIME,
        qt_operacao NUMERIC(19,2),
        qt_operacao_despesa NUMERIC(19,2),
        qt_operacao_honorarios NUMERIC(19,2),
        qt_opercao_sucumbencia NUMERIC(19,2),
        cd_apolice NUMERIC(15),
        id_endosso INT,
        id_sinistro_tipo INT,
        nr_item INT,
        id_pessoa_sinistrado INT,
        cd_causa INT,
        cd_causa_mortis INT,
        cd_moeda INT,
        nm_comunicante VARCHAR(100),
        nr_fone_comunicante VARCHAR(40),
        nm_email_comunicante VARCHAR(100),
        nm_reclamante VARCHAR(100),
        nr_fone_reclamante VARCHAR(40),
        nm_email_reclamante VARCHAR(100),
        id_pessoa_perito INT,
        nm_cidade_ocorrencia VARCHAR(50),
        cd_uf_ocorrencia INT,
        nm_local_ocorrencia TEXT,
        nm_cep_ocorrencia VARCHAR(20),
        nr_dias_sem_funcionamento SMALLINT,
        dv_salvado BIT,
        dv_resseguro BIT,
        dv_juridico BIT,
        nm_pasta_processo_judicial VARCHAR(300),
        nr_processo_juridico VARCHAR(50),
        vl_risco_judicial NUMERIC(19,2),
        vl_causa NUMERIC(19,2),
        dt_citacao_judicial SMALLDATETIME,
        id_tp_perda INT,
        pe_perda_judicial NUMERIC(19,8),
        pe_sucumbencia NUMERIC(19,8),
        pe_juros NUMERIC(19,8),
        nm_autor VARCHAR(100),
        cd_tipo_pessoa_autor VARCHAR(2),
        nr_cnpj_cpf_autor VARCHAR(15),
        cd_uf_processo INT,
        cd_status_sistema INT,
        cd_status_operacional INT,
        cd_usuario VARCHAR(50),
        dt_sistema DATETIME,
        nr_chave_externa VARCHAR(20),
        id_sinistro_solicitacao INT,
        nr_orgao INT,
        nr_ramo INT,
        vl_operacao_reais NUMERIC(19,2),
        vl_cotacao_manual NUMERIC(19,5),
        nr_sinistro_lider VARCHAR(30),
        dv_reserva_padrao BIT,
        id_produto_cobertura INT,
        dv_vl_manual_dit BIT,
        id_cobertura INT,
        dt_registro DATETIME,
        cd_usuario_inclusao VARCHAR(50),
        nm_procedure_versao VARCHAR(100),
        id_sinistro_relacao INT,
        id_pessoa_segurado INT,
        id_sinistro_pasta_judicial INT,
        dt_inicio_juros_judicial SMALLDATETIME,
        dt_inicio_correcao_judicial SMALLDATETIME,
        cd_indicador_judicial INT,
        dt_ajuizamento DATETIME,
        cd_uf_juizo INT,
        nm_cidade_juizo VARCHAR(40),
        nm_orgao_julgador VARCHAR(200),
        nm_tabela_itens VARCHAR(50),
        vl_reclamado NUMERIC(19,2),
        pe_probabilidade NUMERIC(9,5),
        cd_cid INT,
        nr_diarias_contratadas INT,
        id_evento_sinistro INT,
        vl_estimado_carencia NUMERIC(19,2),
        vl_operacao_judicial NUMERIC(19,2),
        dv_seguradora BIT,
        dv_cancela_apolice BIT,
        id_pessoa_condutor INT,
        cd_tp_registro_atendimento INT,
        cd_tp_registro_culpa INT,
        nm_descricao_terceiro TEXT,
        dv_bo BIT,
        nr_bo VARCHAR(100),
        nm_descricao_sinistro TEXT,
        nm_descricao_dano TEXT,
        nm_obs VARCHAR(400),
        dv_veiculo_recuperado BIT,
        dv_sinistrado_igual_segurado BIT,
        nm_placa_veiculo_terceiro_causador VARCHAR(20),
        cd_sinistro_status INT,
        cd_produto INT,
        id_sin_relacao INT,
        nr_sinistro_pai BIGINT,
        nm_registro_atendimento_outros TEXT
    )

    -- Populate temporary table with pre-advice data
    INSERT INTO #pisa_novo_aviso_sinistro (
        id_ramo, dt_ocorrencia, hr_ocorrencia, dt_comunicado,
        qt_operacao, qt_operacao_despesa, qt_operacao_honorarios, qt_opercao_sucumbencia,
        cd_apolice, id_endosso, id_sinistro_tipo, nr_item, id_pessoa_sinistrado,
        nr_sinistro_lider, dv_reserva_padrao, cd_causa, cd_causa_mortis, cd_moeda,
        nm_comunicante, nr_fone_comunicante, nm_email_comunicante, nm_reclamante,
        nr_fone_reclamante, nm_email_reclamante, id_pessoa_perito, nm_cidade_ocorrencia,
        cd_uf_ocorrencia, nm_local_ocorrencia, nm_cep_ocorrencia, nr_dias_sem_funcionamento,
        dv_salvado, dv_resseguro, dv_juridico, nm_pasta_processo_judicial,
        nr_processo_juridico, vl_risco_judicial, vl_causa, dt_citacao_judicial,
        id_tp_perda, pe_perda_judicial, pe_sucumbencia, pe_juros, nm_autor,
        cd_tipo_pessoa_autor, nr_cnpj_cpf_autor, cd_uf_processo, cd_status_sistema,
        cd_status_operacional, cd_usuario, dt_sistema, nr_chave_externa,
        id_sinistro_solicitacao, nr_orgao, nr_ramo, vl_operacao_reais, vl_cotacao_manual,
        id_produto_cobertura, dv_vl_manual_dit, id_cobertura, id_sinistro_relacao,
        id_pessoa_segurado, id_sinistro_pasta_judicial, dt_inicio_juros_judicial,
        dt_inicio_correcao_judicial, cd_indicador_judicial, dt_ajuizamento, cd_uf_juizo,
        nm_cidade_juizo, nm_orgao_julgador, nm_tabela_itens, vl_reclamado, pe_probabilidade,
        cd_cid, nr_diarias_contratadas, id_evento_sinistro, vl_estimado_carencia,
        vl_operacao_judicial, dv_seguradora, dv_cancela_apolice, id_pessoa_condutor,
        cd_tp_registro_atendimento, cd_tp_registro_culpa, nm_descricao_terceiro, dv_bo,
        nr_bo, nm_descricao_sinistro, nm_descricao_dano, nm_obs, dv_veiculo_recuperado,
        dv_sinistrado_igual_segurado, nm_placa_veiculo_terceiro_causador, cd_sinistro_status,
        cd_produto, id_sin_relacao, nr_sinistro_pai, nm_registro_atendimento_outros
    )
    SELECT
        id_ramo = tspa.id_ramo,
        dt_ocorrencia = ISNULL(@dt_ocorrencia, tspa.dt_ocorrencia),
        hr_ocorrencia = ISNULL(@hr_ocorrencia, tspa.hr_ocorrencia),
        dt_comunicado = ISNULL(@dt_comunicado, tspa.dt_comunicado),
        qt_operacao = ISNULL(tspa.vl_total_diarias, tspa.qt_operacao),
        qt_operacao_despesa = tspa.qt_operacao_despesa,
        qt_operacao_honorarios = tspa.qt_operacao_honorarios,
        qt_opercao_sucumbencia = 0,
        cd_apolice = tspa.cd_apolice,
        id_endosso = tspa.id_endosso,
        id_sinistro_tipo = ISNULL(@id_sinistro_tipo, tspa.id_sinistro_tipo),
        nr_item = tspa.nr_item,
        id_pessoa_sinistrado = tspa.id_pessoa_sinistrado,
        nr_sinistro_lider = tspa.nr_sinistro_lider,
        dv_reserva_padrao = tspa.dv_reserva_padrao,
        cd_causa = tspa.cd_causa,
        cd_causa_mortis = tspa.cd_causa_mortis,
        cd_moeda = tspa.cd_moeda,
        nm_comunicante = tspa.nm_comunicante,
        nr_fone_comunicante = tspa.nr_fone_comunicante,
        nm_email_comunicante = tspa.nm_email_comunicante,
        nm_reclamante = tspa.nm_reclamante,
        nr_fone_reclamante = tspa.nr_fone_reclamante,
        nm_email_reclamante = tspa.nm_email_reclamante,
        id_pessoa_perito = tspa.id_pessoa_perito,
        nm_cidade_ocorrencia = tspa.nm_cidade_ocorrencia,
        cd_uf_ocorrencia = tspa.cd_uf_ocorrencia,
        nm_local_ocorrencia = tspa.nm_local_ocorrencia,
        nm_cep_ocorrencia = tspa.nm_cep_ocorrencia,
        nr_dias_sem_funcionamento = tspa.nr_dias_sem_funcionamento,
        dv_salvado = tspa.dv_salvado,
        dv_resseguro = tspa.dv_resseguro,
        dv_juridico = CASE WHEN ISNULL(tspa.dv_juridico, 0) = 1 OR tspa.id_sinistro_tipo = 2 THEN 1 ELSE 0 END,
        nm_pasta_processo_judicial = tspa.nm_pasta_processo_judicial,
        nr_processo_juridico = tspa.nr_processo_juridico,
        vl_risco_judicial = tspa.vl_risco_judicial,
        vl_causa = tspa.vl_causa,
        dt_citacao_judicial = tspa.dt_citacao_judicial,
        id_tp_perda = tspa.id_tp_perda,
        pe_perda_judicial = tspa.pe_perda_judicial,
        pe_sucumbencia = tspa.pe_sucumbencia,
        pe_juros = tspa.pe_juros,
        nm_autor = tspa.nm_autor,
        cd_tipo_pessoa_autor = tspa.cd_tipo_pessoa_autor,
        nr_cnpj_cpf_autor = tspa.nr_cnpj_cpf_autor,
        cd_uf_processo = tspa.cd_uf_processo,
        cd_status_sistema = @cd_status_sistema,
        cd_status_operacional = ISNULL(@cd_status_operacional, tsso.cd_sinistro_status_operacional),
        cd_usuario = @cd_usuario,
        dt_sistema = GETDATE(),
        nr_chave_externa = tspa.nr_chave_externa,
        id_sinistro_solicitacao = tspa.id_sinistro_solicitacao,
        nr_orgao = co.nr_orgao,
        nr_ramo = cr.nr_ramo,
        vl_operacao_reais = tspa.vl_operacao_reais,
        vl_cotacao_manual = tspa.vl_cotacao_manual,
        id_produto_cobertura = tspa.id_produto_cobertura,
        dv_vl_manual_dit = tspa.dv_vl_manual_dit,
        id_cobertura = tspa.id_cobertura,
        id_sinistro_relacao = tspa.id_sinistro_relacao,
        id_pessoa_segurado = ca.Id_pessoa_cliente,
        id_sinistro_pasta_judicial = tspa.id_sinistro_pasta_judicial,
        dt_inicio_juros_judicial = tspa.dt_inicio_juros_judicial,
        dt_inicio_correcao_judicial = tspa.dt_inicio_correcao_judicial,
        cd_indicador_judicial = tspa.cd_indicador_judicial,
        dt_ajuizamento = tspa.dt_ajuizamento,
        cd_uf_juizo = tspa.cd_uf_juizo,
        nm_cidade_juizo = tspa.nm_cidade_juizo,
        nm_orgao_julgador = tspa.nm_orgao_julgador,
        nm_tabela_itens = tspa.nm_tabela_itens,
        vl_reclamado = tspa.vl_Reclamado,
        pe_probabilidade = tspa.pe_probabilidade,
        cd_cid = tspa.cd_cid,
        nr_diarias_contratadas = tspa.nr_diarias_avisadas,
        id_evento_sinistro = tspa.id_evento_sinistro,
        vl_estimado_carencia = tspa.vl_estimado_end,
        vl_operacao_judicial = tspa.vl_operacao_judicial,
        dv_seguradora = tspa.dv_seguradora,
        dv_cancela_apolice = tspa.dv_cancela_apolice,
        id_pessoa_condutor = tspa.id_pessoa_condutor,
        cd_tp_registro_atendimento = tspa.cd_tp_registro_atendimento,
        cd_tp_registro_culpa = tspa.cd_tp_registro_culpa_acidente,
        nm_descricao_terceiro = tspa.nm_descricao_terceiro,
        dv_bo = tspa.dv_bo,
        nr_bo = tspa.nr_bo,
        nm_descricao_sinistro = tspa.nm_descricao_sinistro,
        nm_descricao_dano = tspa.nm_descricao_danos,
        nm_obs = tspa.nm_obs_sinistro,
        dv_veiculo_recuperado = tspa.dv_veiculo_recuperado,
        dv_sinistrado_igual_segurado = tspa.dv_sinistrado_igual_segurado,
        nm_placa_veiculo_terceiro_causador = tspa.nm_placa_veiculo_terceiro_causador,
        cd_sinistro_status = tspa.cd_sinistro_status,
        cd_produto = tspa.cd_produto,
        id_sin_relacao = tspa.id_sin_relacao,
        nr_sinistro_pai = tspa.nr_sinistro_pai,
        nm_registro_atendimento_outros = tspa.nm_registro_atendimento_outros
    FROM sns.t_sinistro_pre_aviso tspa
    JOIN dbo.corp_endosso ce ON ce.id_endosso = tspa.id_endosso
    JOIN dbo.corp_sub_estipulante cse ON cse.id_sub = ce.id_sub
    JOIN dbo.corp_apolice ca ON ca.id_apolice = cse.id_apolice
    JOIN dbo.corp_orgao co ON co.id_orgao = ca.id_orgao
    JOIN dbo.corp_ramo cr ON cr.id_ramo = tspa.id_ramo
    OUTER APPLY (
        SELECT TOP 1 cd_sinistro_status_operacional = tsso1.cd_sinistro_status_operacional
        FROM sns.t_sinistro_status tss
        JOIN sns.t_sinistro_status_operacional tsso1 ON tsso1.id_sinistro_status = tss.id_sinistro_status
        WHERE tss.cd_sinistro_status = @cd_status_sistema
        ORDER BY ISNULL(tsso1.fl_padrao, 0) DESC
    ) tsso
    WHERE tspa.id_sinistro_preaviso = @id_sinistro_preaviso

    -- Calculate legal claim values if applicable
    IF EXISTS (SELECT TOP 1 1 FROM #pisa_novo_aviso_sinistro WHERE id_sinistro_tipo = 2)
    BEGIN
        UPDATE tmp SET
            qt_operacao = tmp.vl_risco_judicial * (tmp.pe_perda_judicial / 100),
            qt_operacao_despesa = 0,
            qt_operacao_honorarios = 0,
            qt_opercao_sucumbencia = (tmp.vl_risco_judicial * (tmp.pe_perda_judicial / 100)) * (tmp.pe_sucumbencia / 100)
        FROM #pisa_novo_aviso_sinistro tmp
        WHERE id_sinistro_tipo = 2
    END

    -- Generate claim numbers
    SET @nr_sinistro_sequencial = (
        SELECT MAX(RIGHT(nr_sinistro, 8) + 1)
        FROM sns.t_sinistro
        WHERE ISNULL(dv_expectativa, 0) = 0
    )

    SET @nr_sinistro_expectativa_sequencial = (
        SELECT MAX(nr_sinistro) + 1
        FROM sns.t_sinistro
        WHERE ISNULL(dv_expectativa, 0) = 1
    )

    -- Update claim numbers based on organization and branch
    UPDATE tmp SET
        nr_sinistro = CASE
            WHEN tmp.id_sinistro_tipo = 4 THEN -- Expected claim
                CONVERT(BIGINT, ISNULL(@nr_sinistro_expectativa_sequencial, '9990000000001'))
            ELSE
                CONVERT(BIGINT,
                    LEFT(CONVERT(VARCHAR(100), tmp.nr_orgao) + '000', 3) +
                    RIGHT('00' + CONVERT(VARCHAR(100), tmp.nr_ramo), 2) +
                    RIGHT('00000000' + ISNULL(@nr_sinistro_sequencial, '00000001'), 8)
                )
        END
    FROM #pisa_novo_aviso_sinistro tmp

    -- Extract calculated values
    SELECT
        @vl_operacao_reais = tmp.vl_operacao_reais,
        @vl_cotacao_manual = tmp.vl_cotacao_manual,
        @cd_moeda = tmp.cd_moeda,
        @id_produto_cobertura = tmp.id_produto_cobertura,
        @id_cobertura = tmp.id_cobertura,
        @id_sinistro_tipo = tmp.id_sinistro_tipo,
        @vl_operacao = ISNULL(@vl_reserva, tmp.qt_operacao),
        @vl_operacao_despesa = tmp.qt_operacao_despesa,
        @vl_operacao_honorarios = tmp.qt_operacao_honorarios,
        @vl_operacao_sucumbencia = tmp.qt_opercao_sucumbencia,
        @dv_juridico = tmp.dv_juridico,
        @nm_pasta_processo_judicial = tmp.nm_pasta_processo_judicial,
        @nr_processo_juridico = tmp.nr_processo_juridico,
        @vl_risco_judicial = tmp.vl_risco_judicial,
        @vl_causa = tmp.vl_causa,
        @dt_citacao_judicial = tmp.dt_citacao_judicial,
        @id_tp_perda = tmp.id_tp_perda,
        @pe_perda_judicial = tmp.pe_perda_judicial,
        @pe_sucumbencia = tmp.pe_sucumbencia,
        @pe_juros = tmp.pe_juros,
        @nm_autor = tmp.nm_autor,
        @cd_tipo_pessoa_autor = tmp.cd_tipo_pessoa_autor,
        @nr_cnpj_cpf_autor = tmp.nr_cnpj_cpf_autor,
        @cd_uf_processo = tmp.cd_uf_processo,
        @id_sinistro_pasta_judicial = tmp.id_sinistro_pasta_judicial,
        @dt_inicio_juros_judicial = tmp.dt_inicio_juros_judicial,
        @dt_inicio_correcao_judicial = tmp.dt_inicio_correcao_judicial,
        @cd_indicador_judicial = tmp.cd_indicador_judicial,
        @dt_ajuizamento = tmp.dt_ajuizamento,
        @cd_uf_juizo = tmp.cd_uf_juizo,
        @nm_cidade_juizo = tmp.nm_cidade_juizo,
        @nm_orgao_julgador = tmp.nm_orgao_julgador,
        @vl_reclamado = tmp.vl_reclamado,
        @pe_probabilidade = tmp.pe_probabilidade,
        @nr_diarias_contratadas = tmp.nr_diarias_contratadas,
        @vl_estimado_carencia = tmp.vl_estimado_carencia,
        @vl_operacao_judicial = tmp.vl_operacao_judicial,
        @dv_seguradora = tmp.dv_seguradora
    FROM #pisa_novo_aviso_sinistro tmp

    -- Start transaction if not already in one
    IF @@TRANCOUNT = 0
    BEGIN
        SELECT @fl_tran_inserir_aviso = 1
        BEGIN TRANSACTION Inserir_Aviso
    END

    -- Insert main claim record
    INSERT INTO sns.t_sinistro (
        nr_sinistro, id_ramo, dt_ocorrencia, hr_ocorrencia, dt_comunicado, qt_operacao,
        id_endosso, nr_item, id_pessoa_sinistrado, nr_sinistro_lider, dv_reserva_padrao,
        cd_causa, cd_causa_mortis, cd_moeda, nm_comunicante, nr_fone_comunicante,
        nm_email_comunicante, nm_reclamante, nr_fone_reclamante, nm_email_reclamante,
        id_pessoa_perito, nm_cidade_ocorrencia, cd_uf_ocorrencia, nm_local_ocorrencia,
        nm_cep_ocorrencia, nr_dias_sem_funcionamento, dv_salvado, dv_resseguro, dv_juridico,
        cd_status_sistema, cd_status_operacional, id_sinistro_tipo, cd_usuario, dt_sistema,
        nr_chave_externa, id_sinistro_solicitacao, dt_registro, cd_usuario_inclusao,
        nm_procedure_versao, id_sinistro_relacao, dv_expectativa, id_pessoa_segurado,
        vl_reclamado, pe_probabilidade, cd_Cid, nr_total_diarias_mov, id_evento_sinistro,
        dv_cancela_apolice, cd_apolice, id_produto_cobertura, dv_vl_manual_dit,
        id_pessoa_condutor, cd_tp_registro_atendimento, cd_tp_registro_culpa,
        nm_descricao_terceiro, dv_bo, nr_bo, nm_descricao_sinistro, nm_descricao_dano,
        nm_obs, dv_veiculo_recuperado, dv_sinistrado_igual_segurado,
        nm_placa_veiculo_terceiro_causador, cd_status_sinistro, cd_produto, id_sin_relacao,
        nr_sinistro_pai, nm_registro_atendimento_outros
    )
    SELECT
        tmp.nr_sinistro, tmp.id_ramo, tmp.dt_ocorrencia, tmp.hr_ocorrencia, tmp.dt_comunicado,
        tmp.qt_operacao, tmp.id_endosso, tmp.nr_item, tmp.id_pessoa_sinistrado,
        tmp.nr_sinistro_lider, tmp.dv_reserva_padrao, tmp.cd_causa, tmp.cd_causa_mortis,
        tmp.cd_moeda, tmp.nm_comunicante, tmp.nr_fone_comunicante, tmp.nm_email_comunicante,
        tmp.nm_reclamante, tmp.nr_fone_reclamante, tmp.nm_email_reclamante, tmp.id_pessoa_perito,
        tmp.nm_cidade_ocorrencia, tmp.cd_uf_ocorrencia, tmp.nm_local_ocorrencia,
        tmp.nm_cep_ocorrencia, tmp.nr_dias_sem_funcionamento, tmp.dv_salvado, tmp.dv_resseguro,
        tmp.dv_juridico, tmp.cd_status_sistema, tmp.cd_status_operacional, tmp.id_sinistro_tipo,
        tmp.cd_usuario, tmp.dt_sistema, tmp.nr_chave_externa, tmp.id_sinistro_solicitacao,
        GETDATE(), @cd_usuario, @nm_procedure_versao, tmp.id_sinistro_relacao,
        CASE WHEN id_sinistro_tipo = 4 THEN 1 ELSE 0 END, tmp.id_pessoa_segurado,
        tmp.vl_reclamado, tmp.pe_probabilidade, tmp.cd_Cid, tmp.nr_diarias_contratadas,
        tmp.id_evento_sinistro, tmp.dv_cancela_apolice, tmp.cd_apolice, tmp.id_produto_cobertura,
        tmp.dv_vl_manual_dit, tmp.id_pessoa_condutor, tmp.cd_tp_registro_atendimento,
        tmp.cd_tp_registro_culpa, tmp.nm_descricao_terceiro, tmp.dv_bo, tmp.nr_bo,
        tmp.nm_descricao_sinistro, tmp.nm_descricao_dano, tmp.nm_obs, tmp.dv_veiculo_recuperado,
        tmp.dv_sinistrado_igual_segurado, tmp.nm_placa_veiculo_terceiro_causador,
        tmp.cd_sinistro_status, tmp.cd_produto, tmp.id_sin_relacao, tmp.nr_sinistro_pai,
        tmp.nm_registro_atendimento_outros
    FROM #pisa_novo_aviso_sinistro tmp

    -- Get generated claim number
    SET @nr_sinistro = (SELECT nr_sinistro FROM #pisa_novo_aviso_sinistro tmp)

    -- Update pre-advice with claim number
    UPDATE tspa SET nr_sinistro = @nr_sinistro
    FROM sns.t_sinistro_pre_aviso tspa
    WHERE tspa.id_sinistro_preaviso = @id_sinistro_preaviso

    -- Success response
    SELECT @cd_retorno = 0,
           @nm_retorno = dbo.sdkfc_mensagem_erro(0, @cd_usuario, NULL, NULL, NULL, NULL, NULL)

END TRY
BEGIN CATCH
    -- Error handling
    IF ISNULL(ERROR_MESSAGE(), '') <> ''
    BEGIN
        SELECT @cd_retorno = CASE WHEN ISNULL(@cd_retorno, 0) < 1 THEN 1 ELSE @cd_retorno END,
               @nm_retorno = 'Procedure: ' + ISNULL(OBJECT_NAME(@@PROCID), '') +
                           ' - Versão ' + ISNULL(CONVERT(VARCHAR(20), @nr_versao_proc), '0') +
                           CASE WHEN OBJECT_NAME(@@PROCID) <> ISNULL(ERROR_PROCEDURE(), OBJECT_NAME(@@PROCID))
                                THEN ' - Erro na Proc: ' + ISNULL(CONVERT(VARCHAR(100), ERROR_PROCEDURE()), '')
                                ELSE '' END +
                           ' - Erro: ' + ISNULL(CONVERT(VARCHAR(300), ERROR_MESSAGE()), '') +
                           CASE WHEN ISNULL(ERROR_LINE(), 0) <> 1
                                THEN ' - linha: ' + CONVERT(VARCHAR(100), ERROR_LINE())
                                ELSE '' END

        IF @@TRANCOUNT > 0 AND @fl_tran_inserir_aviso = 1
        BEGIN
            ROLLBACK TRANSACTION Inserir_Aviso
        END
    END
END CATCH