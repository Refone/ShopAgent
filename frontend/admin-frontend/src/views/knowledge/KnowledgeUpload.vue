<script setup>
import { useKnowledge } from "../../stores/knowledge";

const { pdfFile, uploading, uploadKnowledge } = useKnowledge();
</script>

<template>
  <form class="px-panel cartridge-dock" @submit.prevent="uploadKnowledge">
    <header class="panel-head">
      <h2>RAG LOADER<span>上传规则 PDF</span></h2>
    </header>
    <p class="dock-desc">自动提取文本、分段切块并写入向量</p>
    <label :class="['cartridge-slot', { loaded: pdfFile, busy: uploading }]">
      <input
        type="file"
        accept=".pdf"
        aria-label="选择 PDF 文档"
        @change="pdfFile = $event.target.files?.[0] || null"
      />
      <span class="slot-art" aria-hidden="true"><i></i><i></i><i></i></span>
      <strong>{{ pdfFile ? pdfFile.name : "INSERT CARTRIDGE" }}</strong>
      <small>{{ pdfFile ? "已装载，准备写入" : "点击选择 PDF 文档" }}</small>
    </label>
    <div v-if="uploading" class="progress" aria-hidden="true"><i></i></div>
    <button class="px-btn px-btn-go" :disabled="!pdfFile || uploading">
      {{ uploading ? "向量化入库中…" : "▶ 上传并构建索引" }}
    </button>
  </form>
</template>
