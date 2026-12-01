class ScentTheaterController {
  void Function(Map<String, dynamic> command)? handler;
  void push(Map<String, dynamic> command) => handler?.call(command);
  void pushAll(List<Map<String, dynamic>> commands) { for (final c in commands) { push(c); } }
  void bind(void Function(Map<String, dynamic> command) fn) { handler = fn; }
  void unbind(void Function(Map<String, dynamic> command) fn) { if (handler == fn) handler = null; }
}
