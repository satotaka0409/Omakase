#include "uart.hpp"

#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <sys/stat.h>

extern "C" void _init() {}
extern "C" void _fini() {}

extern "C" int _write(int, const char* ptr, int len) {
    if (ptr == nullptr || len <= 0) {
        return 0;
    }
    omakase::uart::write(reinterpret_cast<const std::uint8_t*>(ptr), static_cast<std::size_t>(len));
    return len;
}

extern "C" int _read(int, char*, int) { return 0; }

extern "C" int _close(int) { return -1; }

extern "C" int _lseek(int, int, int) { return -1; }

extern "C" int _isatty(int) { return 1; }

extern "C" int _fstat(int, struct stat* st) {
    if (st != nullptr) {
        st->st_mode = S_IFCHR;
    }
    return 0;
}

extern "C" int _getpid() { return 1; }

extern "C" int _kill(int, int) {
    errno = EINVAL;
    return -1;
}

extern "C" void* _sbrk(std::ptrdiff_t incr) {
    extern std::uint8_t _end;
    extern std::uint8_t _estack;
    static std::uint8_t* heap = &_end;
    const auto next = reinterpret_cast<std::uintptr_t>(heap) + static_cast<std::uintptr_t>(incr);
    if (next >= reinterpret_cast<std::uintptr_t>(&_estack)) {
        errno = ENOMEM;
        return reinterpret_cast<void*>(-1);
    }
    std::uint8_t* previous = heap;
    heap = reinterpret_cast<std::uint8_t*>(next);
    return previous;
}

extern "C" void _exit(int) {
    while (true) {
    }
}
