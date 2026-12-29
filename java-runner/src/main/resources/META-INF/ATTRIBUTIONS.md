# pyzxing Java Runner

The executable JAR bundles the following runtime components. The coordinates
identify the input artifacts and their accompanying Maven license metadata.

| Maven coordinates | License listed by the project |
| --- | --- |
| `com.google.zxing:core:3.6.0` | Apache License 2.0 |
| `com.google.zxing:javase:3.6.0` | Apache License 2.0 |
| `org.jcommander:jcommander:1.85` | Apache License 2.0 |
| `com.github.jai-imageio:jai-imageio-core:1.4.0` | BSD 3-clause with nuclear disclaimer |
| `com.fasterxml.jackson.core:jackson-databind:2.18.11` | Apache License 2.0 |
| `com.fasterxml.jackson.core:jackson-annotations:2.18.11` | Apache License 2.0 |
| `com.fasterxml.jackson.core:jackson-core:2.18.11` | Apache License 2.0 |

`META-INF/LICENSE` and `META-INF/NOTICE` each contain the original files
from jai-imageio-core and the three Jackson artifacts in the order above.
Some texts occur more than once because multiple artifacts ship them.
ZXing and JCommander declare Apache License 2.0 in their Maven metadata.
The full Apache license text is included in `META-INF/LICENSE`.

Jackson Core also includes code from FastDoubleParser and Schubfach. Its
additional notices are preserved in `META-INF/FastDoubleParser-LICENSE`,
`META-INF/FastDoubleParser-ThirdParty-LICENSE` and `META-INF/Schubfach-LICENSE`.

## pyzxing Runner source

MIT License

Copyright (c) 2020 Chenjie Xu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
