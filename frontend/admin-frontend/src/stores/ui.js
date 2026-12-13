import { ref } from "vue";

const error = ref("");
const notice = ref("");

async function execute(action) {
  error.value = "";
  try {
    await action();
  } catch (cause) {
    error.value = cause.message;
  }
}

export function useUi() {
  return { error, notice, execute };
}
