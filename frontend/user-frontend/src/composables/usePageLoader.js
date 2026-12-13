import { useRoute } from "./useRoute";
import { useCatalog } from "../stores/catalog";
import { useChat } from "../stores/chat";
import { useOrders } from "../stores/orders";
import { useSession } from "../stores/session";
import { useUi } from "../stores/ui";

// Load the data required by the current route. Route is the single source of
// truth; views only render the state produced here.
export async function loadPage() {
  const { session } = useSession();
  const { path, navigate } = useRoute();
  const { error, loading } = useUi();
  const { loadProducts } = useCatalog();
  const { loadChat, loadHistory, pendingConsult, sendPayload } = useChat();
  const { loadOrders, loadOrder, orderId } = useOrders();

  if (!session.token) return;
  error.value = "";
  loading.value = true;
  try {
    if (path.value === "/mall") {
      await loadProducts();
    } else if (path.value === "/" || path.value === "/chat") {
      await loadChat();
      if (pendingConsult.value) {
        const { objectType, objectId } = pendingConsult.value;
        pendingConsult.value = null;
        await sendPayload("object", {
          object_type: objectType,
          object_id: objectId,
        });
      }
    } else if (path.value === "/history") await loadHistory();
    else if (path.value === "/me") await loadOrders();
    else if (orderId.value) await loadOrder();
    else navigate("/mall");
  } catch (cause) {
    error.value = cause.message;
  } finally {
    loading.value = false;
  }
}
