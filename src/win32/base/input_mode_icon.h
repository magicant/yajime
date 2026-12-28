// Copyright 2026 magicant.
// All rights reserved.
//
// Redistribution and use in source and binary forms, with or without
// modification, are permitted provided that the following conditions are
// met:
//
//     * Redistributions of source code must retain the above copyright
// notice, this list of conditions and the following disclaimer.
//     * Redistributions in binary form must reproduce the above
// copyright notice, this list of conditions and the following disclaimer
// in the documentation and/or other materials provided with the
// distribution.
//     * Neither the name of the copyright holder nor the names of its
// contributors may be used to endorse or promote products derived from
// this software without specific prior written permission.
//
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
// "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
// LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
// A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
// OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
// SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
// LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
// DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
// THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
// (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
// OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

#ifndef MOZC_WIN32_BASE_INPUT_MODE_ICON_H_
#define MOZC_WIN32_BASE_INPUT_MODE_ICON_H_

#include <wil/resource.h>
#include <windows.h>

#include <optional>

namespace mozc {
namespace win32 {

enum class InputModeGlyph {
  kHiragana,
  kFullKatakana,
  kHalfKatakana,
  kFullAlphanumeric,
  kHalfAlphanumeric,
  kDirect,
  kDisabled,
};

// Creates the taskbar icon for an input mode in the style of Microsoft IME: a
// plain glyph without an outline, taken from the icon font of Windows.
// Returns null if no icon font is available.
wil::unique_hicon CreateInputModeIcon(InputModeGlyph glyph, int size,
                                      COLORREF color);

// Returns the color of the text and the icons on the taskbar, or std::nullopt
// if it is unknown.
std::optional<COLORREF> GetTaskbarTextColor();

// Creates an antialiased icon of |size| x |size| pixels that shows |glyph| in
// |color| on a transparent background. If |with_underscore| is true, the glyph
// is reduced and an underscore is added to its left. Returns null if the font
// is not installed or does not have the glyph.
// Use CreateInputModeIcon() instead. This is exposed for testing.
wil::unique_hicon CreateGlyphIcon(const wchar_t* font_name, wchar_t glyph,
                                  bool with_underscore, int size,
                                  COLORREF color);

}  // namespace win32
}  // namespace mozc

#endif  // MOZC_WIN32_BASE_INPUT_MODE_ICON_H_
