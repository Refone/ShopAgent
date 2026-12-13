import { ref } from "vue";

import { adminApi } from "../api";
import { useSession } from "./session";
import { useUi } from "./ui";

const knowledgeChunks = ref([]);
const pdfFile = ref(null);
const uploading = ref(false);

async function loadKnowledge() {
  const { session } = useSession();
  const { execute } = useUi();
  await execute(async () => {
    knowledgeChunks.value = await adminApi.knowledgeList(session.token);
  });
}

async function uploadKnowledge() {
  const { session } = useSession();
  const { error, notice } = useUi();
  if (!pdfFile.value) return;
  uploading.value = true;
  error.value = "";
  try {
    const res = await adminApi.uploadKnowledge(session.token, pdfFile.value);
    notice.value = `已上传 ${res.file_name}，切分并向量化 ${res.chunks} 个片段`;
    pdfFile.value = null;
    await loadKnowledge();
  } catch (cause) {
    error.value = cause.message;
  } finally {
    uploading.value = false;
  }
}

export function useKnowledge() {
  return {
    knowledgeChunks,
    pdfFile,
    uploading,
    loadKnowledge,
    uploadKnowledge,
  };
}
