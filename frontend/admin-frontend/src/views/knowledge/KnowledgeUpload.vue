<script setup>
import { useKnowledge } from "../../stores/knowledge";

const { pdfFile, uploading, uploadKnowledge } = useKnowledge();
</script>

<template>
  <form class="panel upload" @submit.prevent="uploadKnowledge">
    <p>RAG KNOWLEDGE</p>
    <div>
      <h2>上传规则 PDF</h2>
      <small>自动提取文本、分段切块并写入向量</small>
    </div>
    <label
      >选择 PDF 文档<input
        type="file"
        accept=".pdf"
        @change="pdfFile = $event.target.files?.[0] || null"
    /></label>
    <button :disabled="!pdfFile || uploading">
      {{ uploading ? "向量化入库中…" : "上传并构建索引" }}
    </button>
  </form>
</template>
