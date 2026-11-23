import shutil
from pathlib import Path
p = Path("frontend/src/Chat.jsx")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
o = t

t = t.replace("  const [loading, setLoading] = useState(false)\n",
              "  const [loading, setLoading] = useState(false)\n  const reqRef = useRef(0)\n", 1)
t = t.replace("  async function openConversation(id) {\n",
              "  async function openConversation(id) {\n    reqRef.current++\n", 1)
t = t.replace("  function newConversation() {\n",
              "  function newConversation() {\n    reqRef.current++\n    setLoading(false)\n", 1)
t = t.replace("    setLoading(true)\n    try {\n      const data = await api.chat(activeId, message)\n      setActiveId(data.conversation_id)",
              "    setLoading(true)\n    const my = reqRef.current\n    try {\n      const data = await api.chat(activeId, message)\n      if (my !== reqRef.current) { refresh(); return }\n      setActiveId(data.conversation_id)", 1)
t = t.replace("        return [...copy, { role: 'assistant', ...data, id: data.assistant_message_id }]\n      })\n      refresh()\n    } catch (e) {\n      guard(e)\n      setMessages((m) => [...m, errorMessage(e)])\n    } finally {\n      setLoading(false)\n    }",
              "        return [...copy, { role: 'assistant', ...data, id: data.assistant_message_id }]\n      })\n      refresh()\n    } catch (e) {\n      guard(e)\n      if (my === reqRef.current) setMessages((m) => [...m, errorMessage(e)])\n    } finally {\n      if (my === reqRef.current) setLoading(false)\n    }", 1)
t = t.replace("activeId={activeId} busy={loading} open={sidebar}", "activeId={activeId} busy={false} open={sidebar}", 1)

if t == o:
    print("rien change")
else:
    shutil.copy(p, str(p) + ".bak19")
    p.write_text(t, encoding="utf-8", newline="\n")
    print("applique")
    for k in ("const reqRef", "reqRef.current++\n    setLoading(false)", "const my = reqRef.current", "busy={false}", "if (my === reqRef.current) setLoading"):
        print("OK " if k in t else "MANQUE", k.replace("\n", " "))
