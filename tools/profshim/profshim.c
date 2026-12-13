/* LD_PRELOAD shim for a test shell: SIGUSR2 stops GJS's own profiler (so the capture is flushed).
 * Needs GJS_ENABLE_PROFILER=1 (so the context has a profiler) and
 * PROFSHIM_OUT=<file>. Never for a real session. */
#include <glib.h>
#include <glib-unix.h>
#include <signal.h>
#include <stdlib.h>
extern void* gjs_context_get_current(void);
extern void* gjs_context_get_profiler(void*);
extern void gjs_profiler_set_filename(void*, const char*);
extern void gjs_profiler_start(void*);
extern void gjs_profiler_stop(void*);
static gboolean on_usr2(gpointer data) {
    void* cx = gjs_context_get_current();
    void* p = cx ? gjs_context_get_profiler(cx) : NULL;
    if (p) { gjs_profiler_stop(p); g_printerr("profshim: stopped\n"); }
    return G_SOURCE_CONTINUE;
}
__attribute__((constructor)) static void init(void) {
    if (g_getenv("GJS_ENABLE_PROFILER")) g_unix_signal_add(SIGUSR2, on_usr2, NULL);
}
