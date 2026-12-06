// SPDX-License-Identifier: Apache-2.0
// Target: Qwen Code v0.29.4. Copyright 2025 Qwen Code for upstream excerpts.
// Enable Qwen Code's own continuation loop for the dedicated fixed-budget Qwen4 profile.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';

const chunk = 'chunk-E7GV6DAC.js';
const sha256 = 'f7212fa8076e224d31723fb7279347436e7159b9ef94e028eeaa0097f3fc204b';

function patch(source, target, replacement) {
    const at = source.indexOf(target);
    if (at < 0 || source.indexOf(target, at + target.length) !== -1) {
        throw new Error('Qwen Code output recovery patch anchor mismatch');
    }
    return source.slice(0, at) + replacement + source.slice(at + target.length);
}

function patchChunk(original) {
    let source = patch(original, 'let successfulRecoveries=0;',
        'let successfulRecoveries=0;let fixedLocalRecovery=false;');
    source = patch(source, 'const effectiveInitialMaxOutputTokens=params.config?.maxOutputTokens??outputCeiling;',
        'const effectiveInitialMaxOutputTokens=params.config?.maxOutputTokens??outputCeiling;'
        + 'fixedLocalRecovery=model==="Qwen4-35B-A3B-oQ8e-mtp"&&cgConfig?.samplingParams?.max_tokens===16384;');
    source = patch(source, 'lastFinishReason===FinishReason.MAX_TOKENS&&!maxTokensEscalated&&!hasUserMaxTokensOverride){maxTokensEscalated=true;',
        'lastFinishReason===FinishReason.MAX_TOKENS&&!maxTokensEscalated&&(!hasUserMaxTokensOverride||fixedLocalRecovery)){maxTokensEscalated=true;');
    source = patch(source, 'let recoveryParams=params;if(shouldEscalateMaxOutputTokens){',
        'let recoveryParams=params;if(shouldEscalateMaxOutputTokens&&!hasUserMaxTokensOverride){');
    source = patch(source, 'const recoveryCeiling=recoveryParams.config?.maxOutputTokens??outputCeiling;',
        'const recoveryCeiling=fixedLocalRecovery?16384:(recoveryParams.config?.maxOutputTokens??outputCeiling);');
    source = patch(source, 'const iterationClampedMaxOutputTokens=clampOutputTokensToWindow(recoveryCeiling,contextWindowForClamp,recoveryPromptEstimate);',
        'const iterationClampedMaxOutputTokens=fixedLocalRecovery?recoveryCeiling:clampOutputTokensToWindow(recoveryCeiling,contextWindowForClamp,recoveryPromptEstimate);');
    source = patch(source, 'debugLogger27.warn(`Recovery attempt ${recoveryCount} failed: ${recoveryError}`);yield',
        'debugLogger27.warn(`Recovery attempt ${recoveryCount} failed: ${recoveryError}`);if(fixedLocalRecovery)throw recoveryError;yield');
    source = patch(source, 'let recoveryCount=0;while', 'let recoveryCount=0;let deferToTools=false;while');
    source = patch(source, 'if(hasFunctionCall){debugLogger27.info("Skipping recovery:', 'if(hasFunctionCall){deferToTools=true;debugLogger27.info("Skipping recovery:');
    source = patch(source, ';break}}}if(lastError){',
        ';break}}if(fixedLocalRecovery&&!deferToTools&&recoveryFinishReason===FinishReason.MAX_TOKENS)'
        + '{throw new Error("Output budget exhausted after 3 automatic continuation attempts. Partial progress is retained. Resume the current task to continue.");}}if(lastError){');
    source = patch(source, 'self2.coalesceRecoveryPairs(successfulRecoveries)',
        'self2.coalesceRecoveryPairs(successfulRecoveries,fixedLocalRecovery)');
    source = patch(source, 'coalesceRecoveryPairs(pairCount){',
        'coalesceRecoveryPairs(pairCount,preserveLocalThinking=false){');
    source = patch(source, 'if(precedingModel.parts){dropDanglingUnsignedTrailingThought(',
        'if(precedingModel.parts&&!preserveLocalThinking){dropDanglingUnsignedTrailingThought(');
    // Resolve the provider configuration in its owning scope and pass a primitive flag.
    source = patch(source,
        'params.config?.abortSignal,{authType,extraRetryErrorCodes})}async*makeFallbackStream',
        'params.config?.abortSignal,{authType,extraRetryErrorCodes},'
        + 'model==="Qwen4-35B-A3B-oQ8e-mtp"&&actualConfig?.samplingParams?.max_tokens===16384)}async*makeFallbackStream');
    source = patch(source, 'abortSignal,retryClassificationContext){const allModelParts=[];',
        'abortSignal,retryClassificationContext,fixedOutputBudget=false){const allModelParts=[];');
    source = patch(source, 'buildOutputRecoveryMessage(lastEntry)}]);yield',
        'buildOutputRecoveryMessage(lastEntry)+(fixedLocalRecovery'
        + '?" Use successful tool receipts as completed work. Do not repeat completed writes, moves, deletions, or other side effects. If completion is uncertain, verify it read-only before acting.":"")}]);yield');
    source = patch(source, 'let acceptedQuietToolResultCompletion=false;if(streamError===null&&!hasToolCall&&(!hasFinishReason||!hasAnyContent||lacksVisibleToolResultProgress)){',
        'let acceptedQuietToolResultCompletion=false;'
        + 'const fixedLocalLength=deferredFinishReason===FinishReason.MAX_TOKENS&&fixedOutputBudget;'
        + 'if(streamError===null&&!hasToolCall&&!fixedLocalLength&&(!hasFinishReason||!hasAnyContent||lacksVisibleToolResultProgress)){');
    // Scope replay checks to the interaction that actually entered output/transport continuation.
    source = patch(source,
        'if(streamEvent.type==="retry"){this.pendingToolCalls.length=0;this.pendingCitations.clear();',
        'if(streamEvent.type==="retry"){'
        + 'if(streamEvent.isContinuation===true&&model==="Qwen4-35B-A3B-oQ8e-mtp"&&typeof this.prompt_id==="string"&&this.chat.outputRecoveryReplay?.promptId!==this.prompt_id){'
        + 'this.chat.outputRecoveryReplay={promptId:this.prompt_id,fingerprints:new Set(this.chat.getHistoryToolCallFingerprints().values())};}'
        + 'this.pendingToolCalls.length=0;this.pendingCitations.clear();');
    source = patch(source,
        'name:name2,args,isClientInitiated:false,prompt_id:this.prompt_id,response_id:this.currentResponseId,',
        'name:name2,args,isClientInitiated:false,prompt_id:this.prompt_id,response_id:this.currentResponseId,'
        + '...this.chat.outputRecoveryReplay&&this.chat.outputRecoveryReplay.promptId===this.prompt_id&&this.chat.outputRecoveryReplay.fingerprints.has(getToolCallFingerprint(name2,args))?{recoveryRepeatRequiresVerification:true}:{},');
    // Keep the normal permission/scheduler path and return an explicit tool result before dispatch.
    source = patch(source,
        'if((reqInfo.wasOutputTruncated||reqInfo.hadIncompleteArguments)&&toolInstance.kind==="edit")',
        'if(reqInfo.recoveryRepeatRequiresVerification&&!(["read","search","think"].includes(toolInstance.kind))){'
        + 'const message="Recovery paused a repeated tool action because a matching tool receipt already exists. The action was not executed. Verify actual state with read-only operations. If repetition is truly required, surface the reason and ask before trying it in a new turn.";'
        + 'return{status:"error",request:reqInfo,tool:toolInstance,response:createErrorResponse(reqInfo,new Error(message),"execution_denied","not_started"),durationMs:0}}'
        + 'if((reqInfo.wasOutputTruncated||reqInfo.hadIncompleteArguments)&&toolInstance.kind==="edit")');
    return source;
}



const [from, to] = process.argv.slice(2);
if (!from?.endsWith('/'+chunk) || !to?.endsWith('/'+chunk) || from === to) {
    throw new Error('Pass official core and a distinct destination in the private Qwen Code package');
}
const original = readFileSync(from);
if (createHash('sha256').update(original).digest('hex') !== sha256) {
    throw new Error('Qwen Code changed. Verify the fixed-budget output recovery integration.');
}
writeFileSync(to, patchChunk(original.toString('utf8')));
